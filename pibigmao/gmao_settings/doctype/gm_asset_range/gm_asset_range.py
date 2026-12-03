# Copyright (c) 2024, pibiCo and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe import _
import json

class GMAssetRange(Document):
	@frappe.whitelist()
	def test_relink_operation(self):
		"""Test the relink operation without making any changes"""
		if not self.asset_class:
			return {
				"can_proceed": False,
				"details": _("Asset Class is required")
			}
		
		# Run validation
		validation = self._validate_relink_operation()
		
		# Get counts and information
		asset_count = frappe.db.count("GM Asset", 
			filters={"id_asset_class": self.asset_class})
		
		affected_work_orders = self._get_affected_work_orders()
		
		# Build detailed test report
		details = f"<b>{_('Test Results:')}</b><br><br>"
		details += f"✓ {_('Asset Class')}: {self.asset_class}<br>"
		details += f"✓ {_('Assets to update')}: {asset_count}<br>"
		details += f"✓ {_('Work Orders (Assigned, no workers) to update manually')}: {len(affected_work_orders)}<br><br>"
		
		if validation["can_proceed"]:
			details += f"<b style='color:green'>{_('All validations passed!')}</b><br>"
			details += f"{_('The operation will only update the modified timestamp.')}<br>"
			details += f"{_('No functional fields (including id_asset) will be changed.')}<br><br>"
			
			if affected_work_orders:
				details += f"<b>{_('Work Orders to manually update:')}</b><br>"
				for wo in affected_work_orders[:5]:
					details += f"• {wo}<br>"
				if len(affected_work_orders) > 5:
					details += f"• ... {_('and')} {len(affected_work_orders) - 5} {_('more')}<br>"
		else:
			details += f"<b style='color:red'>{_('Validation failed:')}</b><br>"
			details += validation["message"]
		
		return {
			"can_proceed": validation["can_proceed"],
			"details": details
		}
	
	@frappe.whitelist()
	def relink_all_assets(self):
		"""
		Safely relink all assets with this asset class.
		This updates the modified timestamp to refresh cached data
		without changing the id_asset field.
		"""
		if not self.asset_class:
			frappe.throw(_("Asset Class is required"))
		
		# Validation: Check if we can safely proceed
		validation_result = self._validate_relink_operation()
		if not validation_result["can_proceed"]:
			frappe.throw(validation_result["message"])
		
		try:
			# Get count for small vs large dataset handling
			asset_count = frappe.db.count("GM Asset", 
				filters={"id_asset_class": self.asset_class})
			
			if asset_count == 0:
				return {
					"success": True,
					"message": _("No assets found to update")
				}
			
			# For small datasets (< 100), update synchronously
			if asset_count < 100:
				updated = self._relink_assets_sync()
				
				# Add comment for audit trail
				self.add_comment('Comment', 
					_('Manually relinked {0} assets with Asset Class {1}').format(
						updated, self.asset_class))
				
				# Get list of affected draft work orders
				affected_work_orders = self._get_affected_work_orders()
				
				message = _("Successfully updated {0} asset(s)").format(updated)
				
				if affected_work_orders:
					message += "\n\n" + _("⚠️ The following Work Orders (status: Assigned, no workers) need manual update:")
					for wo in affected_work_orders[:5]:  # Show max 5
						message += f"\n• {wo}"
					if len(affected_work_orders) > 5:
						message += f"\n• ... and {len(affected_work_orders) - 5} more"
					message += "\n\n" + _("Please re-fill the assets and inspections in these Work Orders.")
				
				return {
					"success": True,
					"message": message
				}
			else:
				# For large datasets, use background job
				frappe.enqueue(
					method='pibigmao.gmao_settings.doctype.gm_asset_range.gm_asset_range.relink_assets_background',
					asset_class=self.asset_class,
					asset_range_name=self.name,
					user=frappe.session.user,
					queue='long',
					timeout=1200,
					job_name=f"Relink {asset_count} assets for {self.asset_class}",
					enqueue_after_commit=True
				)
				
				return {
					"success": True,
					"message": _("Updating {0} assets in background. You will be notified when complete.").format(asset_count)
				}
				
		except Exception as e:
			frappe.log_error(
				message=frappe.get_traceback(),
				title=f"Asset Relink Error - Asset Range: {self.name}"
			)
			frappe.throw(_("Error updating assets: {0}").format(str(e)))
	
	def _relink_assets_sync(self):
		"""
		Synchronous relink for small datasets.
		Uses direct SQL to avoid triggering field recalculations.
		"""
		# Important: We only update modified timestamp, NOT id_asset
		affected_rows = frappe.db.sql("""
			UPDATE `tabGM Asset` 
			SET 
				modified = NOW(),
				modified_by = %(user)s
			WHERE 
				id_asset_class = %(asset_class)s
		""", {
			"user": frappe.session.user,
			"asset_class": self.asset_class
		})
		
		# Clear document cache to ensure fresh data
		frappe.clear_document_cache("GM Asset")
		frappe.db.commit()
		
		# Get actual count of updated records
		updated_count = frappe.db.count("GM Asset", 
			filters={"id_asset_class": self.asset_class})
		
		return updated_count
	
	def _validate_relink_operation(self):
		"""Validate if the relink operation can proceed safely"""
		try:
			# Test 1: Check if we have proper permissions
			if not frappe.has_permission("GM Asset", "write"):
				return {
					"can_proceed": False,
					"message": _("You don't have permission to update GM Assets")
				}
			
			# Test 2: Dry run - Check if the SQL query is valid
			test_sql = """
				SELECT COUNT(*) as count
				FROM `tabGM Asset` 
				WHERE id_asset_class = %(asset_class)s
			"""
			test_result = frappe.db.sql(test_sql, {"asset_class": self.asset_class}, as_dict=True)
			
			# Test 3: Verify no critical fields would be affected
			sample_assets = frappe.db.sql("""
				SELECT name, id_asset, id_asset_class
				FROM `tabGM Asset` 
				WHERE id_asset_class = %(asset_class)s
				LIMIT 5
			""", {"asset_class": self.asset_class}, as_dict=True)
			
			# Verify id_asset field exists and is not empty
			for asset in sample_assets:
				if not asset.get("id_asset"):
					return {
						"can_proceed": False,
						"message": _("Some assets have empty id_asset field. Cannot proceed.")
					}
			
			# Test 4: Check for any locked documents
			locked_assets = frappe.db.sql("""
				SELECT COUNT(*) as count
				FROM `tabGM Asset` 
				WHERE id_asset_class = %(asset_class)s
				AND docstatus = 2
			""", {"asset_class": self.asset_class}, as_dict=True)
			
			if locked_assets[0].count > 0:
				return {
					"can_proceed": False,
					"message": _("Found {0} cancelled assets. Cannot update cancelled documents.").format(locked_assets[0].count)
				}
			
			return {"can_proceed": True, "message": "Validation passed"}
			
		except Exception as e:
			return {
				"can_proceed": False,
				"message": _("Validation error: {0}").format(str(e))
			}
	
	def _get_affected_work_orders(self):
		"""
		Get list of work orders that need manual update.
		Only returns Work Orders with status='Assigned' and no workers assigned.
		"""
		work_orders = frappe.db.sql("""
			SELECT DISTINCT wo.name, wo.work_order_number
			FROM `tabGM Work Order` wo
			JOIN `tabGM Asset Class Item` aci ON aci.parent = wo.name
			LEFT JOIN `tabGM Worker Item` wi ON wi.parent = wo.name
			WHERE wo.docstatus = 0
			AND wo.work_status = 'Assigned'
			AND aci.asset_class = %(asset_class)s
			GROUP BY wo.name, wo.work_order_number
			HAVING COUNT(wi.name) = 0
			ORDER BY wo.creation DESC
		""", {"asset_class": self.asset_class}, as_dict=True)
		
		return [f"{wo.work_order_number} ({wo.name})" for wo in work_orders]

@frappe.whitelist()
def get_linked_assets_count(asset_class):
	"""
	Get count of assets and check for work orders that need manual update.
	Only counts Work Orders with status='Assigned' and no workers assigned.
	"""
	if not asset_class:
		return {"count": 0, "draft_work_orders": 0}
	
	# Get asset count
	asset_count = frappe.db.count("GM Asset", 
		filters={"id_asset_class": asset_class})
	
	# Check for draft work orders that need manual update
	# Only those with status='Assigned' and no workers assigned
	draft_work_orders = frappe.db.sql("""
		SELECT COUNT(DISTINCT wo.name) as count
		FROM `tabGM Work Order` wo
		JOIN `tabGM Asset Class Item` aci ON aci.parent = wo.name
		LEFT JOIN `tabGM Worker Item` wi ON wi.parent = wo.name
		WHERE wo.docstatus = 0
		AND wo.work_status = 'Assigned'
		AND aci.asset_class = %(asset_class)s
		AND wi.name IS NULL
		GROUP BY wo.name
		HAVING COUNT(wi.name) = 0
	""", {"asset_class": asset_class}, as_dict=True)
	
	# The GROUP BY and HAVING ensure we only count Work Orders with zero workers
	draft_count = len(draft_work_orders) if draft_work_orders else 0
	
	return {
		"count": asset_count,
		"draft_work_orders": draft_count
	}

def relink_assets_background(asset_class, asset_range_name, user):
	"""
	Background job for large datasets.
	Includes progress tracking and error handling.
	"""
	try:
		# Set user context
		frappe.set_user(user)
		
		# Get total for progress tracking
		total = frappe.db.count("GM Asset", 
			filters={"id_asset_class": asset_class})
		
		if total == 0:
			return
		
		# Show initial progress
		frappe.publish_progress(
			percent=0, 
			title=_("Relinking Assets"),
			description=_("Starting update of {0} assets...").format(total)
		)
		
		# Perform update in batches for very large datasets
		batch_size = 500
		offset = 0
		
		# Get all asset names to update in batches
		all_assets = frappe.db.sql("""
			SELECT name 
			FROM `tabGM Asset` 
			WHERE id_asset_class = %(asset_class)s
		""", {"asset_class": asset_class}, as_dict=True)
		
		# Process in batches
		for i in range(0, len(all_assets), batch_size):
			batch = all_assets[i:i + batch_size]
			asset_names = [a.name for a in batch]
			
			# Update batch
			frappe.db.sql("""
				UPDATE `tabGM Asset` 
				SET 
					modified = NOW(),
					modified_by = %(user)s
				WHERE 
					name IN %(names)s
			""", {
				"user": user,
				"names": asset_names
			})
			
			percent = min(int(((i + len(batch)) / total) * 100), 99)
			
			# Update progress
			frappe.publish_progress(
				percent=percent, 
				title=_("Relinking Assets"),
				description=_("Updated {0} of {1} assets...").format(
					min(i + len(batch), total), total)
			)
			
			# Commit batch
			frappe.db.commit()
		
		# Clear cache after all updates
		frappe.clear_document_cache("GM Asset")
		
		# Complete progress
		frappe.publish_progress(
			percent=100, 
			title=_("Relinking Complete"),
			description=_("Successfully updated {0} assets").format(total)
		)
		
		# Get affected work orders
		doc = frappe.get_doc("GM Asset Range", asset_range_name)
		affected_work_orders = doc._get_affected_work_orders()
		
		# Build notification message
		notification_msg = _("Successfully relinked {0} assets for Asset Class {1}").format(
			total, asset_class)
		
		if affected_work_orders:
			notification_msg += "\n\n" + _("⚠️ Draft Work Orders requiring manual update:")
			for wo in affected_work_orders[:3]:  # Show max 3 in notification
				notification_msg += f"\n• {wo}"
			if len(affected_work_orders) > 3:
				notification_msg += f"\n• ... and {len(affected_work_orders) - 3} more"
		
		# Send notification
		frappe.publish_realtime(
			event="show_alert",
			message={
				"message": notification_msg,
				"indicator": "green" if not affected_work_orders else "orange"
			},
			user=user
		)
		
		# Add comment to document
		doc = frappe.get_doc("GM Asset Range", asset_range_name)
		doc.add_comment('Comment', 
			_('Background job completed: Relinked {0} assets').format(total))
		
	except Exception as e:
		frappe.log_error(
			message=frappe.get_traceback(),
			title=f"Asset Relink Background Error - Asset Class: {asset_class}"
		)
		
		# Notify user of error
		frappe.publish_realtime(
			event="show_alert",
			message={
				"message": _("Error relinking assets: {0}").format(str(e)),
				"indicator": "red"
			},
			user=user
		)
