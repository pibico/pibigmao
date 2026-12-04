// Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
// License: GNU General Public License v3. See license.txt

frappe.ui.form.on("GM Quotation", {
	setup: function (frm) {
		frm.set_query("quotation_to", function () {
			return {
				filters: {
					name: ["in", ["GM Customer"]],
				},
			};
		});

		frm.set_query("prevdoc_doctype", "items", function () {
			return {
				filters: {
					name: ["in", ["GM Customer"]],
				},
			};
		});

		frm.set_query("customer_address", (doc) => frm.events.address_query(doc));
		frm.set_query("shipping_address_name", (doc) => frm.events.address_query(doc));
	},

	refresh: function (frm) {
		frm.trigger("set_label");
		frm.trigger("set_dynamic_field_label");
		frm.toggle_reqd("party_name", frm.doc.quotation_to);

		frappe.dynamic_link = {
			doc: frm.doc,
			fieldname: "party_name",
			doctype: frm.doc.quotation_to,
		};

		if (frm.doc.__islocal && !frm.doc.valid_till) {
			if (frappe.boot.sysdefaults.quotation_valid_till) {
				frm.set_value(
					"valid_till",
					frappe.datetime.add_days(
						frm.doc.transaction_date,
						frappe.boot.sysdefaults.quotation_valid_till
					)
				);
			} else {
				frm.set_value("valid_till", frappe.datetime.add_months(frm.doc.transaction_date, 1));
			}
		}

		if (
			frm.doc.docstatus == 1 &&
			!["Lost", "Ordered"].includes(frm.doc.status) &&
			frm.has_perm("write")
		) {
			frm.add_custom_button(__("Set as Lost"), () => {
				frm.trigger("set_as_lost_dialog");
			});
		}
	},

	quotation_to: function (frm) {
		frm.trigger("set_label");
		frm.toggle_reqd("party_name", frm.doc.quotation_to);
		frm.trigger("set_dynamic_field_label");
		// frm.set_value("party_name", ""); // removed to set party_name from url for crm integration
		frm.set_value("customer_name", "");
	},

	party_name: function (frm) {
		if (frm.doc.quotation_to == "GM Customer" && frm.doc.party_name) {
			frappe.db.get_value("GM Customer", frm.doc.party_name, "customer_name").then((r) => {
				frm.set_value("customer_name", r.message ? r.message.customer_name : "");
			});
		}
	},

	set_label: function (frm) {
		frm.fields_dict.customer_address.set_label(__(frm.doc.quotation_to + " Address"));
	},

	set_dynamic_field_label: function (frm) {
		if (frm.doc.quotation_to == "GM Customer") {
			frm.set_df_property("party_name", "label", "Customer");
			frm.fields_dict.party_name.get_query = null;
		}
	},

	address_query: function (doc) {
		return {
			query: "frappe.contacts.doctype.address.address.address_query",
			filters: {
				link_doctype: doc.quotation_to,
				link_name: doc.party_name,
			},
		};
	},

	set_as_lost_dialog: function (frm) {
		const dialog = new frappe.ui.Dialog({
			title: __("Set as Lost"),
			fields: [
				{
					fieldtype: "Small Text",
					label: __("Detailed Reason"),
					fieldname: "detailed_reason",
				},
			],
			primary_action: function () {
				const values = dialog.get_values();
				frm.call({
					doc: frm.doc,
					method: "declare_enquiry_lost",
					args: { detailed_reason: values.detailed_reason },
					callback: function (r) {
						dialog.hide();
						frm.reload_doc();
					},
				});
			},
			primary_action_label: __("Declare Lost"),
		});
		dialog.show();
	},

	calculate_row_amount: function (frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		frappe.model.set_value(cdt, cdn, "amount", flt(row.qty) * flt(row.rate));
		frm.events.calculate_totals(frm);
	},

	calculate_totals: function (frm) {
		let total_qty = 0;
		let total = 0;
		(frm.doc.items || []).forEach((row) => {
			total_qty += flt(row.qty);
			total += flt(row.amount);
		});
		frm.set_value("total_qty", total_qty);
		frm.set_value("total", total);
		frm.set_value("net_total", total);
		frm.set_value("grand_total", total);
	},
});

frappe.ui.form.on("GM Quotation Item", {
	item_code: function (frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.item_code) return;
		frappe.db
			.get_value("GM Item", row.item_code, ["item_name", "description", "stock_uom", "item_group"])
			.then((r) => {
				const item = r.message || {};
				frappe.model.set_value(cdt, cdn, {
					item_name: item.item_name,
					description: item.description,
					stock_uom: item.stock_uom,
					uom: row.uom || item.stock_uom,
					conversion_factor: row.conversion_factor || 1,
					item_group: item.item_group,
					qty: row.qty || 1,
				});
			});
	},

	qty: function (frm, cdt, cdn) {
		frm.events.calculate_row_amount(frm, cdt, cdn);
	},

	rate: function (frm, cdt, cdn) {
		frm.events.calculate_row_amount(frm, cdt, cdn);
	},

	items_remove: function (frm) {
		frm.events.calculate_totals(frm);
	},
});
