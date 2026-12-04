# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import frappe
from frappe import _
from frappe.utils.file_manager import save_url

import json, os, re

@frappe.whitelist()
def is_not_administrator():
  # Check if the user does not have either 'Administrator' or 'System Manager' roles
  user_roles = frappe.get_roles(frappe.session.user)
  if 'Administrator' not in user_roles and 'System Manager' not in user_roles:
    return True
  else:
    return False

@frappe.whitelist()
def crud_work_order(operation, parent, child_table, child_data):
  child_data = json.loads(child_data)
  # Fetch the parent doc
  doc = frappe.get_doc("GM Work Order", parent)
  if not doc:
    return {"error": "Work Order not found"}

  if operation == "create":
    new_child = doc.append(child_table, child_data)
    doc.save()
    return {"response": "Child added successfully", "child_name": new_child.name}

  elif operation == "read":
    # Assuming child tables have unique names
    child = next((item for item in doc.get(child_table) if item.name == child_data.get("name")), None)
    if child:
      return child.as_dict()

  elif operation == "update":
    for item in doc.get(child_table):
      if item.name == child_data.get("name"):
        for field, value in child_data.items():
          setattr(item, field, value)
        doc.save()
        return {"response": "Child updated successfully"}

  elif operation == "delete":
    doc.set(child_table, [item for item in doc.get(child_table) if item.name != child_data.get("name")])
    doc.save()
    return {"response": "Child deleted successfully"}

  else:
    return {"error": "Invalid operation"}

@frappe.whitelist()
def get_first_related_project(address):
  if not address:
    return None
  
  # Query to get the first parent Project name from GM Location Item child table
  project_name = frappe.db.sql("""
    SELECT parent
    FROM `tabGM Location Item`
    WHERE address=%s
    AND parenttype='GM Project'
    LIMIT 1
  """, address, as_dict=True)
  
  return project_name[0]['parent'] if project_name else None

@frappe.whitelist()
def get_addresses_from_project(project):
  if not project:
    return []
  
  # Query to get the addresses in the parent Project name from GM Location Item child table
  addresses = frappe.db.sql("""
    SELECT 
      address
    FROM 
      `tabGM Location Item`
    WHERE 
      parent=%s
      AND parenttype='GM Project'
  """, project, as_dict=False)
  
  # Flatten the list of tuples
  addresses = [addr[0] for addr in addresses]
  
  return addresses

@frappe.whitelist()
def get_new_id_asset(preffix):
  if not preffix:
    frappe.throw("Preffix is required")

  # Fetch all assets with the same prefix
  existing_assets = frappe.get_all('GM Asset', filters={'preffix': preffix}, fields=['id_asset'])

  # Extract the numeric part of id_asset and find the maximum
  max_id = 0
  for asset in existing_assets:
    id_asset = asset.id_asset
    try:
      numeric_part = int(id_asset.replace(preffix, ''))
      if numeric_part > max_id:
        max_id = numeric_part
    except ValueError:
      continue

  # Increment the maximum ID by 1 and format with leading zeros
  new_id = max_id + 1
  new_id_asset = f"{preffix}{new_id:06d}"
  
  return new_id_asset

@frappe.whitelist()
def get_assets_by_address(address, asset_classes=None, existing_assets=None):
  filters = {'address': address, 'disabled': 0}

  if asset_classes:
    asset_classes = json.loads(asset_classes)  # Parse JSON string into a list
    if asset_classes:  # Only add to filters if the list is not empty
      filters['id_asset_class'] = ['in', asset_classes]

  if existing_assets:
    existing_assets = json.loads(existing_assets)  # Parse JSON string into a list
    if existing_assets:  # Only add to filters if the list is not empty
      filters['name'] = ['not in', existing_assets]

  assets = frappe.get_all('GM Asset', filters=filters, fields=['name'])
  return assets

@frappe.whitelist()
def fill_assets(work_order, selected_assets):
  selected_assets = json.loads(selected_assets)  # Parse the JSON string into a list of dictionaries
  work_order_doc = frappe.get_doc('GM Work Order', work_order)
  schedule_types = [item.schedule_type for item in work_order_doc.schedule_type]
  
  # Create a set of existing assets in the assets_to_review table
  existing_assets = {row.asset for row in work_order_doc.assets_to_review}
  
  assets_added = 0
  for asset_entry in selected_assets:
    asset = asset_entry.get('asset')
    if not asset or asset in existing_assets:
      continue
    
    asset_doc = frappe.get_doc('GM Asset', asset)
    asset_class = asset_doc.id_asset_class  # Use the correct field name
    if not asset_class:
      continue  # Skip if asset_class is not found
    
    # Determine the asset range based on is_standard and address, project, or customer
    asset_range_doc = None
    if not work_order_doc.is_standard:
      # Attempt to find an asset range by address, then project, and finally customer
      if work_order_doc.address:
        asset_range_doc = frappe.get_value('GM Asset Range', {
          'asset_class': asset_class, 
          'address': work_order_doc.address
        }, 'name')
      
      if not asset_range_doc and work_order_doc.project:
        asset_range_doc = frappe.get_value('GM Asset Range', {
          'asset_class': asset_class, 
          'project': work_order_doc.project
        }, 'name')
      
      if not asset_range_doc:
        asset_range_doc = frappe.get_value('GM Asset Range', {
          'asset_class': asset_class, 
          'customer': work_order_doc.customer
        }, 'name')
    else:
      # For standard assets, fetch the asset range with 'standard' set to 1
      asset_range_doc = frappe.get_value('GM Asset Range', {
        'asset_class': asset_class, 
        'standard': 1
      }, 'name')
    
    if not asset_range_doc:
      frappe.msgprint(f"Asset range not found for asset class {asset_class}")
      continue
    
    # Fetch plan items from the asset range that match the schedule types
    plan_items = frappe.get_all('GM Plan Item', 
                                filters={'parent': asset_range_doc, 'schedule': ['in', schedule_types]}, 
                                fields=['schedule', 'activity', 'def_value', 'remarks'])
    
    if not plan_items:
      continue
    
    # Create Inspection Log
    inspection_log = frappe.new_doc('GM Inspection Log')
    inspection_log.update({
      'work_order': work_order_doc.name,
      'asset': asset,
      'asset_class': asset_class,
      'asset_range': asset_range_doc,
      'maintenance_type': work_order_doc.maintenance_type,
      'work_description': work_order_doc.work_description
    })
    
    # Add plan items to the inspection log's table_qbum
    for item in plan_items:
      inspection_log.append('table_qbum', {
        'maintenance_schedule': item['schedule'],
        'description': item['activity'],
        'value': item['def_value'],
        'remarks': item['remarks']
      })
    
    inspection_log.insert()
    
    # Add the asset and inspection log to the work order's assets_to_review table
    work_order_doc.append('assets_to_review', {
      'asset': asset,
      'inspection_log': inspection_log.name
    })
    
    existing_assets.add(asset)  # Add the asset to the set of existing assets
    assets_added += 1
  
  if assets_added > 0:
    work_order_doc.save()
    frappe.db.commit()
    return f'{assets_added} Assets and Inspection Logs added successfully.'
  else:
    return 'No new assets were added.'

@frappe.whitelist()
def fetch_maintenance_activities(work_order, asset, asset_range):
  work_order_doc = frappe.get_doc('GM Work Order', work_order)
  asset_doc = frappe.get_doc('GM Asset', asset)
  asset_class = asset_doc.id_asset_class

  if not asset_class:
    frappe.throw(f"Asset class not found for asset {asset}")

  schedule_types = [item.schedule_type for item in work_order_doc.schedule_type]

  # Fetch plan items from the asset range that match the schedule types
  plan_items = frappe.get_all('GM Plan Item', filters={'parent': asset_range, 'schedule': ['in', schedule_types]}, fields=['schedule', 'activity', 'def_value', 'remarks'])

  return plan_items

@frappe.whitelist()
def bulk_update_participants(work_order, participants):
  try:
    doc = frappe.get_doc("GM Work Order", work_order)
    participants = frappe.parse_json(participants)
        
    for participant in participants:
      for i, worker in enumerate(doc.workers_assigned):
        if worker.name == participant['name']:
          doc.workers_assigned[i].update({
            "start_time": participant['start_time'],
            "finish_time": participant['finish_time'],
            "sales_qty": participant['sales_qty']
          })
          break
        
    doc.save()
    return {"success": True, "message": _("All participants updated successfully")}
  except Exception as e:
    frappe.log_error(f"Failed to bulk update participants: {str(e)}")
    return {"success": False, "message": _("Failed to update participants"), "error": str(e)}

import frappe

@frappe.whitelist()
def fetch_asset_details(work_order_name):
  work_order = frappe.get_doc("GM Work Order", work_order_name)
  assets_data = []

  for asset_item in work_order.assets_to_review:
    asset = frappe.get_doc("GM Asset", asset_item.asset)
    asset_data = {
      "name": asset_item.asset,
      "asset_inspection": asset_item.inspection_log,
      "completed": asset_item.completed,
      "in_fault": asset_item.in_fault,
      "data_sheet": []
    }

    for data_item in asset.data_sheet:
      asset_data["data_sheet"].append({
        "title": data_item.title,
        "value": data_item.value
      })

    assets_data.append(asset_data)

  return assets_data

@frappe.whitelist()
def update_inspection_log(inspection_log_name, updated_activities):
  try:
    doc = frappe.get_doc("GM Inspection Log", inspection_log_name)
    activities = json.loads(updated_activities)
    
    # Clear existing activities
    doc.table_qbum = []
    
    # Add all activities as new
    for activity in activities:
      doc.append("table_qbum", {
        "name": activity.get('name'),  # Preserve the original name if it exists
        "maintenance_schedule": activity.get('maintenance_schedule'),
        "description": activity.get('description'),
        "value": activity.get('value', '')
      })
    
    doc.save()
    frappe.db.commit()
    
    return "Inspection Log updated successfully"
  except Exception as e:
    frappe.log_error(f"Error updating Inspection Log: {str(e)}")
    return f"Error updating Inspection Log: {str(e)}"

@frappe.whitelist()
def update_asset_completed(work_order, asset_inspection, completed):
  try:
    doc = frappe.get_doc("GM Work Order", work_order)
    for asset in doc.assets_to_review:
      if asset.inspection_log == asset_inspection:
        asset.completed = 1 if completed == 'true' else 0
        break
    doc.save()
    frappe.db.commit()
    return {"success": True}
  except Exception as e:
    frappe.log_error(f"Error updating asset completion status: {str(e)}")
    return {"success": False, "error": str(e)}
  
@frappe.whitelist()
def create_asset_with_inspection_log(work_order, asset):
    try:
        # Get the work order
        wo = frappe.get_doc("GM Work Order", work_order)
        
        # Create a new GM Inspection Log
        inspection_log = frappe.get_doc({
            "doctype": "GM Inspection Log",
            "asset": asset,
            "work_order": work_order,
            "table_qbum": [{
                "maintenance_schedule": "O-Otro",
                "description": _("Enter the description of the work performed"),
                "value": ""
            }]
        })
        inspection_log.insert()
        
        # Add the asset to the work order's assets_to_review
        wo.append("assets_to_review", {
            "asset": asset,
            "inspection_log": inspection_log.name
        })
        wo.save()
        
        frappe.db.commit()
        
        return {"success": True, "message": _("Asset and Inspection Log created successfully")}
    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(f"Error creating asset with inspection log: {str(e)}")
        return {"success": False, "message": _("Failed to create Asset and Inspection Log")}

@frappe.whitelist()
def remove_asset_and_inspection_log(work_order, asset_inspection):
    try:
        # Get the Work Order document
        wo_doc = frappe.get_doc("GM Work Order", work_order)
        
        # Find and remove the asset from assets_to_review
        for asset in wo_doc.assets_to_review:
            if asset.inspection_log == asset_inspection:
                wo_doc.assets_to_review.remove(asset)
                break
        
        # Save the Work Order document
        wo_doc.save()
        
        # Delete the Inspection Log
        frappe.delete_doc("GM Inspection Log", asset_inspection)
        
        frappe.db.commit()
        
        return {"success": True, "message": _("Asset and Inspection Log removed successfully")}
    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(f"Error removing asset and inspection log: {str(e)}")
        return {"success": False, "message": _("Failed to remove Asset and Inspection Log")}

@frappe.whitelist()
def create_follow_up_work_order(original_work_order, responsible=None):
    original_doc = frappe.get_doc("GM Work Order", original_work_order)
    
    # Create a new work order
    new_work_order = frappe.new_doc("GM Work Order")
    new_work_order.work_description = f"Seguimiento: {original_doc.work_description}"
    new_work_order.project = original_doc.project
    new_work_order.address = original_doc.address
    new_work_order.responsible = responsible or original_doc.responsible  # Use the selected responsible or fallback to the original one
    new_work_order.maintenance_type = original_doc.maintenance_type
    new_work_order.work_priority = original_doc.work_priority
    new_work_order.work_status = "Assigned"
    new_work_order.follow_up_from = original_doc.name
    
    # Generate the work order number
    abbreviation = frappe.db.get_value("GM Maintenance Type", new_work_order.maintenance_type, "abbreviation")
    new_work_order.work_order_number = generate_work_order_number(abbreviation)
    
    # Insert the new work order
    new_work_order.insert()
    
    # Copy assets to review and create new inspection logs
    for asset in original_doc.assets_to_review:
        new_asset = new_work_order.append("assets_to_review", {})
        new_asset.asset = asset.asset
        
        # Create a new GM Inspection Log
        new_inspection_log = frappe.new_doc("GM Inspection Log")
        new_inspection_log.asset = asset.asset
        new_inspection_log.work_order = new_work_order.name
        new_inspection_log.asset_class = frappe.get_value("GM Asset", asset.asset, "id_asset_class")
        new_inspection_log.maintenance_type = new_work_order.maintenance_type
        new_inspection_log.work_description = new_work_order.work_description
        
        # Add a default entry to the table_qbum
        new_inspection_log.append("table_qbum", {
            "maintenance_schedule": "O-Otro",
            "description": _("Enter the description of the follow-up work performed"),
            "value": ""
        })
        
        new_inspection_log.insert()
        
        # Associate the new inspection log with the asset in the new work order
        new_asset.inspection_log = new_inspection_log.name
    
    # Save the new work order again to update the assets_to_review table
    new_work_order.save()
    
    return new_work_order.name

def generate_work_order_number(abbreviation):
    existing_numbers = frappe.get_all(
        'GM Work Order',
        filters={'work_order_number': ('like', f'{abbreviation}%')},
        fields=['work_order_number'],
        order_by='name desc'
    )
    
    next_number = 1
    if existing_numbers:
        numbers = []
        for num in existing_numbers:
            # Extract only the numeric part after abbreviation
            match = re.match(r'^\d+', num.work_order_number.replace(abbreviation, ''))
            numbers.append(int(match.group(0)) if match else 0)
        next_number = max(numbers) + 1
    
    formatted_number = f"{next_number:09d}"
    return f"{abbreviation}{formatted_number}"

@frappe.whitelist()
def fetch_equipment_details(work_order_name):
    try:
        work_order = frappe.get_doc("GM Work Order", work_order_name)
        equipment_details = []

        for worker in work_order.workers_assigned:
            # Check if this is equipment (activity_type is 'KM')
            if worker.activity_type == 'KM':
                worker_doc = frappe.get_doc("GM Worker", worker.worker)
                
                equipment_data = {
                    "name": worker.name,
                    "worker": worker.worker,
                    "worker_name": worker_doc.worker_name,
                    "activity_type": worker.activity_type,
                    "start_time": worker.start_time,
                    "finish_time": worker.finish_time,
                    "sales_qty": worker.sales_qty,
                    "description": worker.description,
                    "resource_type": worker_doc.resource_type,
                    # Add any other relevant fields that are common to both workers and equipment
                }
                
                equipment_details.append(equipment_data)

        return equipment_details

    except frappe.DoesNotExistError:
        frappe.throw(_("Work Order {0} not found").format(work_order_name))
    except Exception as e:
        frappe.log_error(f"Error fetching equipment details: {str(e)}")
        frappe.throw(_("An error occurred while fetching equipment details"))

@frappe.whitelist()
def update_asset_fault_status(work_order, asset_name, in_fault):
    try:
        # Convert in_fault to boolean
        in_fault = frappe.parse_json(in_fault)
        
        frappe.logger().info(f"Updating asset fault status: Work Order: {work_order}, Asset: {asset_name}, In Fault: {in_fault}")
        
        in_fault = 1 if in_fault else 0
        
        # Update the asset's fault status
        asset = frappe.get_doc('GM Asset', asset_name)
        asset.in_fault = in_fault
        asset.save()
        
        # Update the corresponding asset in the work order
        work_order_doc = frappe.get_doc('GM Work Order', work_order)
        asset_updated = False
        for asset_review in work_order_doc.assets_to_review:
            if asset_review.asset == asset_name:
                asset_review.in_fault = in_fault
                asset_updated = True
                break
        
        if not asset_updated:
            frappe.logger().warning(f"Asset {asset_name} not found in work order {work_order}")
            return {"success": False, "message": f"Asset {asset_name} not found in work order"}
        
        work_order_doc.save()
        
        frappe.db.commit()
        frappe.logger().info(f"Asset fault status updated successfully for {asset_name}")
        return {
            "success": True, 
            "message": "Asset fault status updated successfully", 
            "updated_asset_name": asset_name,
            "in_fault": in_fault  # Add this line to return the updated status
        }
    except Exception as e:
        frappe.db.rollback()
        error_message = f"Error updating asset fault status: {str(e)}"
        frappe.logger().error(error_message)
        return {"success": False, "message": error_message}
        
@frappe.whitelist()
def create_corrective_work_order(original_work_order, faulty_asset):
    original_doc = frappe.get_doc("GM Work Order", original_work_order)
    
    new_work_order = frappe.new_doc("GM Work Order")
    new_work_order.work_description = f"Correctivo para {faulty_asset}: {original_doc.work_description}"
    new_work_order.project = original_doc.project
    new_work_order.address = original_doc.address
    new_work_order.responsible = original_doc.responsible
    new_work_order.maintenance_type = "Correctivo"  # Set to Corrective
    new_work_order.work_priority = original_doc.work_priority
    new_work_order.work_status = "Assigned"
    new_work_order.follow_up_from = original_work_order
    
    # Generate the work order number
    abbreviation = 'CO'
    new_work_order.work_order_number = generate_work_order_number(abbreviation)
    
    # Insert the new work order
    new_work_order.insert()
    
    # Add only the faulty asset to review and create a new corrective inspection log
    for asset in original_doc.assets_to_review:
        if asset.asset == faulty_asset:
            new_asset = new_work_order.append("assets_to_review", {})
            new_asset.asset = asset.asset
            
            # Create a new GM Inspection Log for corrective maintenance
            new_inspection_log = frappe.new_doc("GM Inspection Log")
            new_inspection_log.asset = asset.asset
            new_inspection_log.work_order = new_work_order.name
            new_inspection_log.asset_class = frappe.get_value("GM Asset", asset.asset, "id_asset_class")
            new_inspection_log.maintenance_type = new_work_order.maintenance_type  # Set to Corrective
            new_inspection_log.work_description = new_work_order.work_description
            
            # Add a default entry to the table_qbum for corrective maintenance
            new_inspection_log.append("table_qbum", {
                "maintenance_schedule": "",
                "description": _("Enter the description of the corrective work to be performed"),
                "value": ""
            })
            
            new_inspection_log.insert()
            
            # Associate the new inspection log with the asset in the new work order
            new_asset.inspection_log = new_inspection_log.name
            break  # We only need to add the faulty asset
    
    # Save the new work order again to update the assets_to_review table
    new_work_order.save()
    
    return {"success": True, "name": new_work_order.name, "message": "Corrective work order created successfully"}

@frappe.whitelist()
def update_preventive_work_order_fault(work_order, asset_name, in_fault):
  try:
    doc = frappe.get_doc("GM Work Order", work_order)
    for asset in doc.assets_to_review:
      if asset.asset == asset_name:
        asset.in_fault = 1 if in_fault else 0
        break
    doc.save()
    frappe.db.commit()
    return {"message": "success"}
  except Exception as e:
    frappe.log_error(f"Error updating preventive work order fault status: {str(e)}")
    return {"message": "error", "error": str(e)}

@frappe.whitelist()
def get_valid_attachments(doctype, docname):
    attachments = frappe.get_all('File', 
        filters={
            'attached_to_doctype': doctype,
            'attached_to_name': docname
        },
        fields=['name', 'file_name', 'file_url', 'is_private', 'content_hash']
    )
    
    valid_attachments = []
    for attachment in attachments:
        file_path = frappe.get_site_path() + attachment.file_url
        if os.path.exists(file_path):
            valid_attachments.append(attachment)
        else:
            print(f"File not found: {file_path}")
            # Optionally, you can delete the File record here if the file doesn't exist
            # frappe.delete_doc('File', attachment.name)
    
    return valid_attachments

from frappe.utils.file_manager import add_attachments

@frappe.whitelist()
def attach_file_to_asset(file_doc, asset_name):
    try:
        # Convert file_doc from JSON string to dict if necessary
        if isinstance(file_doc, str):
            file_doc = frappe.parse_json(file_doc)
        
        # Get the File document
        file = frappe.get_doc("File", file_doc.get("name"))
        
        # Attach the existing file to the GM Asset
        add_attachments("GM Asset", asset_name, [file.name])
        
        return {"success": True, "message": "File attached successfully to GM Asset"}
    except Exception as e:
        frappe.log_error(f"Error attaching file to GM Asset: {str(e)}")
        return {"success": False, "message": str(e)}

@frappe.whitelist()
def get_user_customer_permissions(user):
    """
    Get list of customer values from User Permission for current user.
    Returns:
        list: List of customer names from User Permission
    """
    user_permissions = frappe.get_all(
        "User Permission",
        filters={
            "user": user,
            "allow": "GM Customer"
        },
        fields=["for_value"]
    )
    
    return [p.for_value for p in user_permissions]

@frappe.whitelist()
def get_assigned_work_orders_count():
    # Get the current user's employee
    employee_name = frappe.db.get_value('GM Employee', {'user_id': frappe.session.user}, 'name')  
    if not employee_name:
        return 0  # No employee found for the user
    # Get the GM Worker associated with the employee
    gm_worker_name = frappe.db.get_value('GM Worker', {'employee': employee_name}, 'name')
    
    if not gm_worker_name:
        return 0  # No GM Worker found for the employee

    # Count assigned work orders for the GM Worker
    count = frappe.db.count('GM Work Order', filters={
        'responsible': gm_worker_name,
        'work_status': 'Assigned'
    })
    
    return count