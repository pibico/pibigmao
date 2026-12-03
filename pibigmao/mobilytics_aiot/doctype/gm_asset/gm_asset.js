// Copyright (c) 2024, pibiCo and contributors
// For license information, please see license.txt

// Define the function globally
window.showImageModal = function(url) {
  const modalImage = document.getElementById('modal-image');
  modalImage.src = url;
  $('#imageModal').modal('show');
};

function loadGallery(frm) {
  frappe.call({
    method: "frappe.client.get_list",
    args: {
      doctype: "File",
      filters: {
        attached_to_doctype: "GM Asset",
        attached_to_name: frm.docname
      },
      fields: ["file_url", "file_name", "creation"]
    },
    callback: function(response) {
      const attachments = response.message.map(att => ({
        url: att.file_url,
        file_name: att.file_name,
        creation: att.creation
      }));
      
      if (attachments.length > 0) {
        // If there are attachments, generate the gallery HTML
        const galleryHTML = renderGallery(attachments);
        
        // Set the generated HTML to the options property of the 'pictures' field
        frm.set_df_property('pictures', 'options', galleryHTML);
        frm.refresh_field('pictures');
      } else {
        // Clear the gallery if no attachments are present
        frm.set_df_property('pictures', 'options', '');
        frm.refresh_field('pictures');
      }
    }
  });
}

function renderGallery(attachments) {
  const modalHTML = `
    <div class="modal fade" id="imageModal" tabindex="-1" role="dialog" aria-labelledby="imageModalLabel" aria-hidden="true">
      <div class="modal-dialog modal-dialog-centered" role="document">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title" id="imageModalLabel">Image Preview</h5>
            <button type="button" class="close" data-dismiss="modal" aria-label="Close">
              <span aria-hidden="true">&times;</span>
            </button>
          </div>
          <div class="modal-body">
            <img src="" id="modal-image" class="img-fluid" alt="Image Preview">
          </div>
        </div>
      </div>
    </div>
  `;

  const cardsHTML = attachments.map(attachment => {
    const fileExtension = attachment.url.split('.').pop().toLowerCase();
    let preview;

    if (['jpg', 'jpeg', 'png', 'gif'].includes(fileExtension)) {
      // Image preview
      preview = `<img src="${attachment.url}" class="card-img-top img-thumbnail" alt="${attachment.file_name}" onclick="showImageModal('${attachment.url}')">`;
    } else if (fileExtension === 'pdf') {
      // PDF preview using an iframe
      preview = `<iframe src="${attachment.url}" class="card-img-top" style="width: 100%; height: 200px;" frameborder="0"></iframe>`;
    } else {
      // Fallback for unsupported file types
      preview = `<div class="card-body">Unsupported file type: ${attachment.file_name}</div>`;
    }

    return `
      <div class="col-md-4 mb-4">
        <div class="card">
          ${preview}
          <div class="card-body">
            <h5 class="card-title">${attachment.file_name}</h5>
            <p class="card-text">${new Date(attachment.creation).toLocaleDateString()}</p>
          </div>
        </div>
      </div>
    `;
  }).join('');

  return `
    <div class="row">
      ${cardsHTML}
    </div>
    ${modalHTML}
  `;
}

frappe.ui.form.on('GM Asset', {
	onload: function(frm) {
    if (frm.doc.address && !frm.doc.project) {
      // Call the server-side method to get related projects
      frappe.call({
        method: "pibigmao.gmao_settings.utils.get_first_related_project",
        args: {
          address: frm.doc.address
        },
        callback: function(response) {
          if (response.message) {
            const project_name = response.message
            frm.set_value('project', project_name);
            frm.refresh_field('project');
          }
        },
        error: function(err) {
          console.error("Error fetching related project:", err);
        }
      });
    }
  },
  refresh: function(frm) {
    if(!frm.doc.__islocal && frm.doc.address) {
      frappe.db.get_doc("Address", frm.doc.address).then(address => {
        // Fallback for undefined fields with empty string
        const address_line1 = address.address_line1 || '';
        const postal_code = address.postal_code || '';
        const city = address.city || '';
        const state = address.state || '';
        const country = address.country || '';

        const address_html = `
          <div class="container">
            <p><b>${address_line1}</b></p>
            <p>${postal_code}-${city} <b>(${state})</b> <big>${country}</big></p>
          </div>
        `;

        // Set the formatted address HTML to the address_html field on the form
        frm.set_df_property('address_html', 'options', address_html);
        frm.refresh_field('address_html');
        
        frm.save();
      }).catch(err => {
        console.error("Error fetching address:", err);
      });
    }
    
    loadGallery(frm);
    gmFileDescription(frm);
  },
  project: function(frm) {
    if (frm.doc.project) {
      frm.set_value('address', null);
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
  },
  address: function(frm) {
    if (frm.doc.address && !frm.doc.project) {
      // Call the server-side method to get related projects
      frappe.call({
        method: "pibigmao.gmao_settings.utils.get_first_related_project",
        args: {
          address: frm.doc.address
        },
        callback: function(response) {
          if (response.message) {
            const project_name = response.message
            frm.set_value('project', project_name);
            frm.refresh_field('project');
          }
        },
        error: function(err) {
          console.error("Error fetching related project:", err);
        }
      });
    }
  },
  preffix: function(frm) {
    if (frm.doc.preffix) {
      frappe.call({
        method: 'pibigmao.gmao_settings.utils.get_new_id_asset',
        args: {
          preffix: frm.doc.preffix
        },
        callback: function(r) {
          if (r.message) {
            frm.set_value('id_asset', r.message);
          }
        }
      });
    }
  },
  validate: function(frm) {
    if (!frm.doc.id_asset && frm.doc.preffix) {
      frappe.call({
        method: 'pibigmao.gmao_settings.utils.get_new_id_asset',
        args: {
          preffix: frm.doc.preffix
        },
        callback: function(r) {
          if (r.message) {
            frm.set_value('id_asset', r.message);
          }
        }
      });
    }
  }
});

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