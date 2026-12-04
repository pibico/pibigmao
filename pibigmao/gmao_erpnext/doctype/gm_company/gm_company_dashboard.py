from frappe import _


def get_data():
	return {
		"fieldname": "company",
		"transactions": [
			{"label": _("Pre Sales"), "items": ["GM Quotation"]},
			{"label": _("Orders"), "items": ["GM Delivery Note"]},
			{"label": _("Projects"), "items": ["GM Project"]},
		],
	}
