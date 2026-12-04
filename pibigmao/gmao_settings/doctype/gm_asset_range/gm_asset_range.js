// Copyright (c) 2024, pibiCo and contributors
// For license information, please see license.txt

frappe.ui.form.on('GM Asset Range', {
  refresh: function(frm) {
    // Add relink button only for saved documents with asset_class
    if (!frm.is_new() && frm.doc.asset_class) {
      // Add Test button for dry run
      frm.add_custom_button(__('Test Relink'), function() {
        frappe.call({
          method: 'test_relink_operation',
          doc: frm.doc,
          callback: function(r) {
            if (r.message) {
              let title = r.message.can_proceed ? __('Test Passed') : __('Test Failed');
              let indicator = r.message.can_proceed ? 'green' : 'red';
              frappe.msgprint({
                title: title,
                message: r.message.details,
                indicator: indicator
              });
            }
          }
        });
      }, __('Actions'));
      
      frm.add_custom_button(__('Relink All Assets'), function() {
        // First get count of affected assets
        frappe.call({
          method: 'pibigmao.gmao_settings.doctype.gm_asset_range.gm_asset_range.get_linked_assets_count',
          args: {
            asset_class: frm.doc.asset_class
          },
          callback: function(r) {
            if (r.message) {
              const count = r.message.count;
              const draft_work_orders = r.message.draft_work_orders || 0;
              
              if (count === 0) {
                frappe.msgprint(__('No assets found with this Asset Class.'));
                return;
              }
              
              let message = __('This will refresh {0} asset(s) linked to Asset Class "{1}".', [count, frm.doc.asset_class]);
              
              if (draft_work_orders > 0) {
                message += '\n\n' + __('⚠️ Warning: There are {0} Work Order(s) in "Assigned" status with no workers that need attention:', [draft_work_orders]);
                message += '\n' + __('• These Work Orders contain assets and inspections based on the OLD Asset Range configuration');
                message += '\n' + __('• After updating, you must manually re-fill the assets and inspections in these Work Orders');
                message += '\n' + __('• Only Work Orders with status "Assigned" and no workers assigned are listed');
              }
              
              message += '\n\n' + __('This operation will update the assets to use the latest Asset Range configuration.');
              message += '\n\n' + __('Do you want to continue?');
              
              frappe.confirm(
                message,
                function() {
                  // User confirmed, proceed with relink
                  frm.call({
                    method: 'relink_all_assets',
                    doc: frm.doc,
                    freeze: true,
                    freeze_message: __('Updating assets...'),
                    callback: function(r) {
                      if (r.message && r.message.success) {
                        frappe.show_alert({
                          message: r.message.message,
                          indicator: 'green'
                        }, 5);
                      }
                    },
                    error: function(r) {
                      frappe.msgprint(__('Error updating assets. Please check error logs.'));
                    }
                  });
                }
              );
            }
          }
        });
      }, __('Actions'));
    }
  },
  customer: function(frm) {
    if (frm.doc.customer) {
      // Filter project based on the selected customer
      frm.set_query('project', function() {
        return {
          filters: {
            'customer': frm.doc.customer
          }
        };
      });
    } else {
      // Clear project field if customer is cleared
      frm.set_value('project', null);
    }
  },
  project: function(frm) {
    if (frm.doc.project) {
      // Get the project document to check its gm_locations
      frappe.db.get_doc('GM Project', frm.doc.project)
        .then(project_doc => {
          let location_names = project_doc.gm_locations.map(location => location.address);
          
          // Filter address field based on the locations available in the project
          frm.set_query('address', function() {
            return {
              filters: [
                ['name', 'in', location_names]
              ]
            };
          });
        });
    } else {
      // Clear address field if project is cleared
      frm.set_value('address', null);
    }
  }
});