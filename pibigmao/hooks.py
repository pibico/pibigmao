from . import __version__ as app_version

app_name = "pibigmao"
app_title = "pibigmao"
app_publisher = "pibiCo"
app_description = "GMAO HVAC with AI and IoT"
app_icon = "octicon octicon-file-directory"
app_color = "grey"
app_email = "pibico.sl@gmail.com"
app_license = "MIT"

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/pibigmao/css/pibigmao.css"
app_include_js = "/assets/pibigmao/js/pibigmao.js"

# include js, css files in header of web template
# web_include_css = "/assets/pibigmao/css/pibigmao.css"
# web_include_js = "/assets/pibigmao/js/pibigmao.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "pibigmao/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

brand_html = '<div><img style="max-height: 45px;" src="/assets/pibigmao/images/logo.svg"> pibigmao</div>'

website_context = {
  "favicon": "/assets/pibigmao/favicon.ico",
  "splash_image": "/assets/pibigmao/images/logo_large.svg",
  "app_name": "pibigmao",
  "app_logo": "/assets/pibigmao/images/logo.svg"
}

# include js in page
# page_js = {"page" : "public/js/file.js"}

app_include_icons = [
	"pibigmao/icons/timeless/icons.svg"
]

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
#	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Installation
# ------------

# before_install = "pibigmao.install.before_install"
# after_install = "pibigmao.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "pibigmao.uninstall.before_uninstall"
# after_uninstall = "pibigmao.uninstall.after_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "pibigmao.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
#	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
#	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

# override_doctype_class = {
#	"ToDo": "custom_app.overrides.CustomToDo"
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
#	"*": {
#		"on_update": "method",
#		"on_cancel": "method",
#		"on_trash": "method"
#	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
#	"all": [
#		"pibigmao.tasks.all"
#	],
#	"daily": [
#		"pibigmao.tasks.daily"
#	],
#	"hourly": [
#		"pibigmao.tasks.hourly"
#	],
#	"weekly": [
#		"pibigmao.tasks.weekly"
#	]
#	"monthly": [
#		"pibigmao.tasks.monthly"
#	]
# }

# Testing
# -------

# before_tests = "pibigmao.install.before_tests"

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
#	"frappe.desk.doctype.event.event.get_events": "pibigmao.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
#	"Task": "pibigmao.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Request Events
# ----------------
# before_request = ["pibigmao.utils.before_request"]
# after_request = ["pibigmao.utils.after_request"]

# Job Events
# ----------
# before_job = ["pibigmao.utils.before_job"]
# after_job = ["pibigmao.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
#	{
#		"doctype": "{doctype_1}",
#		"filter_by": "{filter_by}",
#		"redact_fields": ["{field_1}", "{field_2}"],
#		"partial": 1,
#	},
#	{
#		"doctype": "{doctype_2}",
#		"filter_by": "{filter_by}",
#		"partial": 1,
#	},
#	{
#		"doctype": "{doctype_3}",
#		"strict": False,
#	},
#	{
#		"doctype": "{doctype_4}"
#	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
#	"pibigmao.auth.validate"
# ]

fixtures = [
  {
    "dt": "Custom Field",
    "filters": {"fieldname": ["like", "gm_%"]}
  },
  {
    "dt": "Workspace",
    "filters": {
      "module": ["in", ["Mobilytics AIoT", "GMAO Settings"]]
    }
  },
  {
    "dt": "Print Format",
    "filters": {
      "module": ["in", ["Mobilytics AIoT", "GMAO Settings"]]
    }
  },
  {
    "dt": "Custom HTML Block",
    "filters": {"name": ["like", "GM%"]}
  },
  {
    "dt": "Client Script",
    "filters": {"name": ["like", "gm_%"]}
  },
  # Removed: DocType (Address, Stock, UOM, etc.) - core ERPNext doctypes, not app fixtures
  # Removed: UOM, Warehouse, Item Group, Translation, Item - unfiltered site-wide data
  {
    "dt": "Role",
    "filters": {
      "name": ["in", ["GMAO Administrator", "GMAO User"]]
    }
  },
  "GM Region",
  "GM Province",
  "GM Maintenance Type",
  "GM Preventive Maintenance" ,
  "GM Asset Family",
  "GM System",
  "GM Asset Class",
  "GM Asset Range",
  "GM Data Type",
  "GM Activity Type"
]