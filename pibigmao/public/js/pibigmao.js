document.addEventListener('DOMContentLoaded', function() {
  frappe.call({
    method: "pibigmao.gmao_settings.utils.is_not_administrator",
    callback: function(r) {
      if (r.message) {
        // Load the CSS file dynamically if the user is not Administrator
        $('<link>', {
           rel: 'stylesheet',
           type: 'text/css',
           href: '/assets/pibigmao/css/desk_pibigmao.css'
        }).appendTo('head');
      }
    }
  });
});