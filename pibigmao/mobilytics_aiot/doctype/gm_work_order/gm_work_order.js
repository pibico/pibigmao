frappe.ui.form.on('GM Work Order', {
  onload: function(frm) {
    setup_project_query(frm);
    setup_address_query(frm);
    setup_delivery_note_query(frm);
    fill_address(frm);
  },
  
  refresh: function(frm) {
    set_asset_query(frm);
    set_inspection_log_query(frm);
    setup_address_query(frm);
    fill_address(frm);
    
    //frm.page.set_secondary_action(frappe.utils.icon('workflow', 'sm'), function() {
    frm.page.add_action_icon('workflow', function() {  
      const currentOrder = JSON.parse(localStorage.getItem('currentOrder'));
      const currentDocName = frm.doc.name; // Get the current document name from the form
      // Check if the current order from local storage is not the same as doc.name
      if (!currentOrder || (currentOrder.name !== currentDocName)) {
        // Update local storage to reflect the current order
        localStorage.setItem('currentOrder', JSON.stringify(frm.doc));
      }
      // Navigate to the desired workspace page if currentDocName is valid
      if (currentDocName) {
        // Redirect to the "mobilytics-aiot" workspace with the current doc name as a parameter
        frappe.set_route('mobilytics-aiot', { docname: currentDocName });
      } else {
        // Output an error message for an invalid document name
        frappe.show_alert({ message: __('Document Name is invalid.'), indicator: 'red' });
      }
    }, 'sm', __('Return')).addClass("btn btn-default btn-primary");

    
    if (frm.doc.maintenance_type === 'Preventivo') {
      frm.add_custom_button(__('Fill Assets'), function() {
        show_fill_assets_dialog(frm);
      });
    }
    
    // Add the "Create Follow-Up Work Order" button for finished work orders
    if (frm.doc.work_status === 'Finished' && frm.doc.maintenance_type !== 'Preventivo') {
      frm.add_custom_button(__('Follow-Up'), function() {
        show_follow_up_responsible_dialog(frm);
      });
    }
    
    gmFileDescription(frm);    
  },

  maintenance_type: function(frm) {
    generate_work_order_number(frm);
  },
  
  responsible: function(frm) {
    if (frm.doc.responsible) {
      frm.set_value('work_status', 'Assigned');
      frm.refresh_field('work_status');
    }
  },
  
  project: function(frm) {
    frm.set_value('address', null);
    setup_address_query(frm);
  },
  
  address: function(frm) {
    fill_address(frm);
  },
  
  before_submit: function(frm) {
    if (frm.doc.work_status !== 'Finished') {
      // Throw error to prevent submission
      frappe.throw(__('Work Order cannot be submitted unless the Work Status is "Finished".'));
      return false;
    }
    
    return true;
  }
});

function show_follow_up_responsible_dialog(frm) {
  let dialog = new frappe.ui.Dialog({
    title: __('Select Responsible for Follow-Up'),
    fields: [
      {
        label: 'Responsible',
        fieldname: 'responsible',
        fieldtype: 'Link',
        options: 'GM Worker',
        default: frm.doc.responsible,
        reqd: 1
      }
    ],
    primary_action_label: 'Create Follow-Up',
    primary_action(values) {
      console.log(values);
      // Pass the selected responsible to the follow-up creation function
      create_follow_up_work_order(frm, values.responsible);
      dialog.hide();
    }
  });
  
  dialog.show();
}

async function gmFileDescription(frm) {
  var liElements = document.querySelectorAll('li.attachment-row');
	if (liElements && liElements.length > 0 ) {
	    liElements.forEach(function(liElement) {
	        let nameFileHref = liElement.querySelector('a[href]:not([href=""])');
          let nameFile = nameFileHref.getAttribute('href').split('/').pop();
	        frappe.db.get_value("File", nameFile, "gm_file_description").then(function(res) {
    	        let resp = (res && res.message ? res.message : {} );
                if (resp && resp.gm_file_description && resp.gm_file_description !== "") {
    	            var fileElement = liElement.querySelector('a.ellipsis[title]:not([title=""])');
                  fileElement.textContent = resp.gm_file_description;
                  fileElement.setAttribute('title', resp.gm_file_description);
                }
	        });
	    });
	}
}

function create_follow_up_work_order(frm, responsible) {
  frappe.call({
    method: 'pibigmao.gmao_settings.utils.create_follow_up_work_order',
    args: {
      original_work_order: frm.doc.name,
      responsible: responsible
    },
    callback: function(r) {
      if (r.message) {
        frappe.show_alert({
          message: __('Follow-Up Work Order created successfully'),
          indicator: 'green'
        });
        frappe.set_route('Form', 'GM Work Order', r.message);
      }
    }
  });
}

function show_fill_assets_dialog(frm) {
  let existing_assets = (frm.doc.assets_to_review || []).map(row => row.asset);
  
  let dialog = new frappe.ui.Dialog({
    size: 'large',
    title: 'Select Assets',
    fields: [
      {
        fieldtype: 'Button',
        fieldname: 'fill_all_assets',
        label: 'Fill All Assets'
      },
      {
        fieldtype: 'Table',
        fieldname: 'selected_assets',
        label: 'Selected Assets',
        fields: [
          {
            fieldtype: 'Link',
            fieldname: 'asset',
            options: 'GM Asset',
            in_list_view: 1,
            label: 'Asset',
            get_query: function() {
              let selected_assets = dialog.fields_dict.selected_assets.grid.get_data().map(row => row.asset);

              let filters = [
                ['GM Asset', 'address', '=', frm.doc.address],
                ['GM Asset', 'disabled', '=', 0],
                ['GM Asset', 'name', 'not in', selected_assets],
                ['GM Asset', 'name', 'not in', existing_assets],
              ];

              if (frm.doc.asset_classes && frm.doc.asset_classes.length > 0) {
                let asset_class_ids = frm.doc.asset_classes.map(ac => ac.asset_class);
                filters.push(['GM Asset', 'id_asset_class', 'in', asset_class_ids]);
              }

              return { filters: filters };
            }
          }
        ]
      }
    ],
    primary_action_label: 'Save',
    primary_action: function() {
      let data = dialog.get_values();
      fill_assets(frm, data.selected_assets);
      dialog.hide();
    }
  });

  dialog.fields_dict.fill_all_assets.input.onclick = function() {
    let asset_class_ids = frm.doc.asset_classes ? frm.doc.asset_classes.map(ac => ac.asset_class) : [];
    fill_all_assets(dialog, frm.doc.address, asset_class_ids, existing_assets);
  };

  dialog.show();
}

function fill_all_assets(dialog, address, asset_classes, existing_assets) {
  frappe.call({
    method: 'pibigmao.gmao_settings.utils.get_assets_by_address',
    args: {
      address: address,
      asset_classes: JSON.stringify(asset_classes),
      existing_assets: JSON.stringify(existing_assets)
    },
    callback: function(response) {
      let assets = response.message;
      let table = dialog.fields_dict.selected_assets.grid;
      let data = table.get_data();

      let added_count = 0;
      assets.forEach(asset => {
        if (!data.some(row => row.asset === asset.name) && !existing_assets.includes(asset.name)) {
          data.push({ asset: asset.name });
          added_count++;
        }
      });

      table.df.data = data;
      table.refresh();
      
      if (added_count === 0) {
        frappe.show_alert(__('No new assets found.'));
      } else {
        frappe.show_alert(__(`Added ${added_count} new assets to the list.`));
      }
    },
    error: function(error) {
      console.error('Error fetching assets by address:', error);
      frappe.show_alert(__('Error fetching assets by address'), 5);
    }
  });
}


function fill_assets(frm, selected_assets, dialog) {
  frappe.call({
    method: 'pibigmao.gmao_settings.utils.fill_assets',
    args: {
      work_order: frm.doc.name,
      selected_assets: JSON.stringify(selected_assets)
    },
    callback: function(response) {
      if (response.message) {
        frm.refresh_field('assets_to_review');
        //dialog.hide();
      }
    },
    error: function(error) {
      console.error('Error filling assets:', error);
    }
  });
}

function fill_address(frm) {
  if (frm.doc.address) {
    frappe.call({
      method: 'frappe.client.get',
      args: {
        doctype: 'Address',
        name: frm.doc.address
      },
      callback: function(r) {
        if (r.message) {
          let address = r.message;
          let address_details = `
            <h4 class="m-0 p-0">${__("Address")}</h4>
            <p class="m-0 p-0">${address.address_line1 || ''}<br>
              ${address.address_line2 || ''}<br>
              ${address.city || ''}<br>
              ${address.state || ''}<br>
              ${address.pincode || ''}</p>
          `;
          frm.fields_dict.address_html.$wrapper.html(address_details);
        }
      }
    });
  } else {
    frm.fields_dict.address_html.$wrapper.html('');
  }
}

function set_asset_query(frm) {
  frm.fields_dict['assets_to_review'].grid.get_field('asset').get_query = function() {
    return {
      filters: {
        'address': frm.doc.address,
        'disabled': 0
      }
    };
  };
}

function set_inspection_log_query(frm) {
  frm.fields_dict['assets_to_review'].grid.get_field('inspection_log').get_query = function(doc, cdt, cdn) {
    var child = locals[cdt][cdn];
    var filters = {};
    if (child.asset) {
      filters['asset'] = child.asset;
    }
    return { filters: filters };
  };
}

function setup_project_query(frm) {
  frm.set_query('project', function() {
    return {
      filters: {
        'status': 'Open'
      }
    };
  });
}

function setup_address_query(frm) {
  if (frm.doc.project) {
    frappe.call({
      method: 'pibigmao.gmao_settings.utils.get_addresses_from_project',
      args: {
        project: frm.doc.project
      },
      callback: function(r) {
        if (r.message && r.message.length > 0) {
          frm.set_query('address', function() {
            return {
              filters: [
                ['name', 'in', r.message]
              ]
            };
          });
        } else {
          frm.set_query('address', function() {
            return {
              filters: {
                name: ''
              }
            };
          });
        }
      }
    });
  } else {
    frm.set_query('address', function() {
      return {
        filters: {
          name: ''
        }
      };
    });
  }
}

function generate_work_order_number(frm) {
  let abbreviation = frm.doc.abbreviation;
  frappe.db.get_list('GM Work Order', {
    fields: ['work_order_number'],
    filters: {
      'work_order_number': ['like', abbreviation + '%']
    },
    order_by: 'name desc'
  }).then(records => {
    let nextNumber = 1;
    if (records.length > 0) {
      let numbers = records.map(record => {
        // Extract only the numeric part after abbreviation and before any text
        let match = record.work_order_number.replace(abbreviation, '').match(/^\d+/);
        return match ? parseInt(match[0]) : 0;
      });
      nextNumber = Math.max(...numbers) + 1;
    }
    let formattedNumber = nextNumber.toString().padStart(9, '0');
    frm.set_value('work_order_number', abbreviation + formattedNumber);
  });
}

function setup_delivery_note_query(frm) {
  frm.set_query('delivery_note', function() {
    let filters = { 'docstatus': 1 };
    if (frm.doc.project) {
      filters['project'] = frm.doc.project;
    }
    return { filters: filters };
  });
}
