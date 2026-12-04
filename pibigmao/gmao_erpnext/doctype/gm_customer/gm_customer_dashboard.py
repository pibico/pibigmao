from frappe import _


def get_data():
	return {
		"fieldname": "customer",
		"non_standard_fieldnames": {
			"GM Quotation": "party_name",
		},
		"dynamic_links": {
			"party_name": ["GM Customer", "quotation_to"],
		},
		"transactions": [
			{"label": _("Pre Sales"), "items": ["GM Quotation"]},
			{"label": _("Orders"), "items": ["GM Delivery Note"]},
			{"label": _("Projects"), "items": ["GM Project"]},
		],
	}
