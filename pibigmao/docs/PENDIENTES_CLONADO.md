# Pendientes del clonado (fase 3b y siguientes)

Generado en la fase 3a (2026-12-04). Los 15 doctypes de ERPNext se han copiado en `gmao_erpnext/doctype/` con su nombre GM, 
pero el código `.py`/`.js` se ha dejado tal cual, salvo el nombre de la clase y las referencias a sí mismo. Aquí se anota lo que hay que adaptar.

## 1. Otros pendientes detectados en la fase 3a

- **`quotation_to` de GM Quotation:** tiene `default: "Customer"` y es el puntero del Dynamic Link `party_name`. Con solo Frappe + pibigmao no existe el doctype "Customer"; habrá que cambiarlo a "GM Customer" (la regla 7 mantiene los Dynamic Links de momento). Lo mismo para los valores de `prevdoc_doctype` en GM Quotation Item.
- **Roles de ERPNext en los permisos** de los clones (Sales User, Stock Manager, Projects User, HR User, Accounts User…): Frappe los crea al instalar (`make_module_and_roles`). Decidir si se cambian por GMAO Administrator / GMAO User o se dejan.
- **Orden de instalación:** `check_link_table_options` exige que el doctype del Link ya exista al sincronizar. Comprobarlo en la fase 4 (los clones se enlazan entre sí, por ejemplo GM Company ↔ GM Warehouse).
- **Heatmap de GM Project:** `get_timeline_data` en `gm_project.py` consulta `tabTimesheet Detail`; hay que pasarla a `tabGM Timesheet Detail` o quitar el heatmap.
- **Campos borrados que el código sigue usando** (items de GM Delivery Note, taxes, price list, cost_center, accounts…): aparecerán al adaptar cada fichero.
- **Ficheros copiados sin tocar:** `test_records.json`, `README.md`, `help.md`, `gm_project_dashboard.html`, `gm_item/templates/*.html` y `gm_delivery_note/patches/` (el patch no está en `patches.txt`, así que no se ejecuta).
- **Fuera de la fase 3a**, según `DECISIONES_CLONADO_pibigmao.md`: pasar los custom fields de Project/Employee a campos normales de GM Project/GM Employee; crear los custom fields gm_position/gm_latitude/gm_longitude sobre Address; cambiar los Link del resto de pibigmao, utils.py, gm_work_order.py, gm_asset_range.js, gm_asset.js, Custom HTML Blocks y workspaces a los nombres GM; la limpieza aprobada.

## 2. Referencias a erpnext en el código (imports, rutas de métodos, `erpnext.*` en JS)

Total: 255 líneas en 30 ficheros.

### `gm_company/gm_company.js` (12)

```
4: frappe.provide("erpnext.company");
99: erpnext.company.setup_queries(frm);
175: erpnext.company.set_chart_of_accounts_options(frm.doc);
190: erpnext.company.set_chart_of_accounts_options(frm.doc);
195: method: "erpnext.setup.doctype.transaction_deletion_record.transaction_deletion_record.is_deletion_doc_running",
220: method: "erpnext.setup.doctype.company.company.create_transaction_deletion_request",
244: erpnext.company.set_chart_of_accounts_options = function (doc) {
248: method: "erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts.get_charts_for_country",
264: erpnext.company.setup_queries = function (frm) {
308: erpnext.company.set_custom_query(frm, v);
330: erpnext.company.set_custom_query(frm, v);
336: erpnext.company.set_custom_query = function (frm, v) {
```

### `gm_company/gm_company.py` (6)

```
26: from erpnext.accounts.doctype.account.account import get_account_currency
27: from erpnext.setup.doctype.terms_and_conditions.terms_and_conditions import validate_terms_and_conditions
28: from erpnext.setup.setup_wizard.operations.taxes_setup import setup_taxes_and_charges
395: from erpnext.accounts.doctype.account.chart_of_accounts.chart_of_accounts import create_charts
830: module_name = f"erpnext.regional.{frappe.scrub(country)}.setup.setup"
1077: from erpnext.setup.doctype.transaction_deletion_record.transaction_deletion_record import (
```

### `gm_company/gm_company_tree.js` (2)

```
3: get_tree_nodes: "erpnext.setup.doctype.company.company.get_children",
4: add_tree_node: "erpnext.setup.doctype.company.company.add_node",
```

### `gm_customer/gm_customer.js` (10)

```
9: method: "erpnext.selling.doctype.customer.customer.make_quotation",
14: method: "erpnext.selling.doctype.customer.customer.make_opportunity",
17: "Bank Account": () => erpnext.utils.make_bank_account(frm.doc.doctype, frm.doc.name),
31: account_currency: erpnext.utils.get_party_account_currency(doc, d.company),
54: query: "erpnext.selling.doctype.customer.customer.get_customer_primary",
64: query: "erpnext.selling.doctype.customer.customer.get_customer_primary",
130: erpnext.toggle_naming_series();
164: erpnext.utils.make_pricing_rule(frm.doc.doctype, frm.doc.name);
191: erpnext.utils.set_party_dashboard_indicators(frm);
244: method: "erpnext.accounts.doctype.party_link.party_link.create_party_link",
```

### `gm_customer/gm_customer.py` (12)

```
23: from erpnext import get_company_currency
24: from erpnext.accounts.party import (
29: from erpnext.controllers.website_list_for_contact import (
33: from erpnext.stock.doctype.price_list.price_list import validate_default_price_list_side
34: from erpnext.utilities.transaction_base import TransactionBase
46: from erpnext.accounts.doctype.allowed_to_transact_with.allowed_to_transact_with import (
49: from erpnext.accounts.doctype.party_account.party_account import PartyAccount
50: from erpnext.selling.doctype.customer_credit_limit.customer_credit_limit import (
53: from erpnext.selling.doctype.sales_team.sales_team import SalesTeam
54: from erpnext.utilities.doctype.portal_user.portal_user import PortalUser
402: from erpnext.crm.utils import copy_comments, link_communications
668: "server_action": "erpnext.selling.doctype.customer.customer.send_emails",
```

### `gm_delivery_note/gm_delivery_note.js` (38)

```
8: frappe.provide("erpnext.stock");
9: frappe.provide("erpnext.stock.delivery_note");
10: frappe.provide("erpnext.accounts.dimensions");
12: erpnext.accounts.taxes.setup_tax_filters("Sales Taxes and Charges");
13: erpnext.accounts.taxes.setup_tax_validations("GM Delivery Note");
14: erpnext.sales_common.setup_selling_controller();
29: erpnext.queries.setup_queries(frm, "Warehouse", function () {
30: return erpnext.queries.warehouse(frm.doc);
32: erpnext.queries.setup_warehouse_query(frm);
51: if (erpnext.is_perpetual_inventory_enabled(doc.company)) {
63: if (erpnext.is_perpetual_inventory_enabled(doc.company)) {
78: erpnext.stock.delivery_note.set_print_hide(frm.doc);
92: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice",
117: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_inter_company_purchase_receipt",
135: erpnext.stock.DeliveryNoteController = class DeliveryNoteController extends (
136: erpnext.selling.SellingController
166: erpnext.utils.map_current_doc({
167: method: "erpnext.selling.doctype.sales_order.sales_order.make_delivery_note",
208: erpnext.utils.map_current_doc({
209: method: "erpnext.stock.doctype.pick_list.pick_list.create_dn_for_pick_lists",
233: get_query_method: "erpnext.stock.doctype.pick_list.pick_list.get_pick_list_query",
300: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_packing_slip",
313: erpnext.accounts.ledger_preview.show_accounting_ledger_preview(this.frm);
314: erpnext.accounts.ledger_preview.show_stock_ledger_preview(this.frm);
318: if (erpnext.is_perpetual_inventory_enabled(doc.company)) {
366: erpnext.stock.delivery_note.set_print_hide(doc, dt, dn);
371: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_shipment",
387: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice",
394: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_installation_note",
401: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_sales_return",
408: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_delivery_trip",
418: erpnext.setup_serial_or_batch_no();
422: erpnext.setup_serial_or_batch_no();
437: method: "erpnext.stock.doctype.delivery_note.delivery_note.update_delivery_note_status",
449: extend_cscript(cur_frm.cscript, new erpnext.stock.DeliveryNoteController({ frm: cur_frm }));
460: erpnext.accounts.dimensions.update_dimension(frm, frm.doctype);
465: var aii_enabled = erpnext.is_perpetual_inventory_enabled(frm.doc.company);
470: erpnext.stock.delivery_note.set_print_hide = function (doc, cdt, cdn) {
```

### `gm_delivery_note/gm_delivery_note.py` (25)

```
20: from erpnext.accounts.party import CROSS_PARTY_FIELD_NO_MAP, get_due_date
21: from erpnext.controllers.accounts_controller import _get_taxes_and_charges, merge_taxes
22: from erpnext.controllers.mapper import get_qty_already_mapped
23: from erpnext.controllers.selling_controller import SellingController
24: from erpnext.setup.doctype.terms_and_conditions.terms_and_conditions import clear_inapplicable_terms
25: from erpnext.stock.stock_ledger import validate_reserved_stock
26: from erpnext.stock.utils import get_bin_qty_map
40: from erpnext.accounts.doctype.pricing_rule_detail.pricing_rule_detail import PricingRuleDetail
41: from erpnext.accounts.doctype.sales_taxes_and_charges.sales_taxes_and_charges import (
44: from erpnext.selling.doctype.sales_team.sales_team import SalesTeam
45: from erpnext.stock.doctype.delivery_note_item.delivery_note_item import DeliveryNoteItem
46: from erpnext.stock.doctype.packed_item.packed_item import PackedItem
318: from erpnext.stock.doctype.packed_item.packed_item import make_packing_list
428: from erpnext.stock.serial_batch_bundle import SerialBatchCreation
607: from erpnext.stock.doctype.stock_reservation_entry.stock_reservation_entry import (
669: from erpnext.stock.doctype.stock_reservation_entry.stock_reservation_entry import (
709: from erpnext.selling.doctype.customer.customer import (
762: from erpnext.stock.doctype.pick_list.pick_list import update_pick_list_status
874: from erpnext.stock.doctype.pick_list.pick_list import get_moved_entries
1124: from erpnext.controllers.website_list_for_contact import get_list_context
1367: from erpnext.controllers.sales_and_purchase_return import get_returned_serial_nos
1368: from erpnext.stock.utils import get_valid_serial_nos
1538: from erpnext.controllers.sales_and_purchase_return import make_return_doc
1559: from erpnext.accounts.doctype.sales_invoice.sales_invoice import (
1755: from erpnext.stock.doctype.purchase_receipt.purchase_receipt import get_returned_qty_of_rows
```

### `gm_delivery_note/gm_delivery_note_list.js` (3)

```
52: method: "erpnext.stock.doctype.delivery_note.delivery_note.make_delivery_trip",
74: erpnext.bulk_transaction_processing.create(doclist, "GM Delivery Note", "Sales Invoice");
80: erpnext.bulk_transaction_processing.create(doclist, "GM Delivery Note", "Packing Slip");
```

### `gm_employee/gm_employee.js` (7)

```
4: frappe.provide("erpnext.setup");
5: erpnext.setup.EmployeeController = class EmployeeController extends frappe.ui.form.Controller {
15: query: "erpnext.controllers.queries.employee_query",
25: erpnext.toggle_naming_series();
32: "Bank Account": () => erpnext.utils.make_bank_account(frm.doc.doctype, frm.doc.name),
81: method: "erpnext.setup.doctype.employee.employee.create_user",
95: cur_frm.cscript = new erpnext.setup.EmployeeController({
```

### `gm_employee/gm_employee.py` (2)

```
16: from erpnext.utilities.transaction_base import delete_events
35: from erpnext.controllers.status_updater import validate_status
```

### `gm_employee/gm_employee_tree.js` (3)

```
2: get_tree_nodes: "erpnext.setup.doctype.employee.employee.get_children",
7: options: ["All Companies"].concat(erpnext.utils.get_tree_options("company")),
9: default: erpnext.utils.get_tree_default("company"),
```

### `gm_item/gm_item.js` (25)

```
4: frappe.provide("erpnext.item");
78: erpnext.item.setup_queries(frm);
171: erpnext.item.show_single_variant_dialog(frm);
178: erpnext.item.show_multiple_variants_dialog(frm);
186: erpnext.item.show_modal_for_manufacturers(frm);
209: erpnext.toggle_naming_series();
212: erpnext.item.edit_prices_button(frm);
213: erpnext.item.toggle_attributes(frm);
216: erpnext.item.make_dashboard(frm);
243: erpnext.item.weight_to_validate(frm);
261: method: "erpnext.stock.doctype.item.item.get_asset_naming_series",
299: erpnext.item.toggle_attributes(frm);
340: $.extend(erpnext.item, {
349: query: "erpnext.controllers.queries.get_expense_account",
361: query: "erpnext.controllers.queries.get_income_account",
505: erpnext.item.item_dashboard = new erpnext.stock.ItemDashboard({
509: method: "erpnext.stock.dashboard.item_dashboard.get_data",
512: erpnext.item.item_dashboard.refresh();
558: method: "erpnext.controllers.item_variant.get_variant",
746: method: "erpnext.controllers.item_variant.enqueue_multiple_variant_creation",
895: method: "erpnext.controllers.item_variant.get_variant",
923: method: "erpnext.controllers.item_variant.create_variant",
961: method: "erpnext.stock.doctype.item.item.get_item_attribute",
1030: method: "erpnext.stock.doctype.item.item.get_uom_conv_factor",
1081: "There are two options to maintain valuation of stock. FIFO (first in - first out) and Moving Average. To understand this topic in detail please visit <a href='
```

### `gm_item/gm_item.py` (30)

```
27: import erpnext
28: from erpnext.controllers.item_variant import (
35: from erpnext.setup.doctype.uom.uom import validate_uoms_are_enabled
36: from erpnext.setup.utils import get_exchange_rate
37: from erpnext.stock.doctype.item_default.item_default import ItemDefault
38: from erpnext.stock.utils import get_valuation_method
66: from erpnext.stock.doctype.item_barcode.item_barcode import ItemBarcode
67: from erpnext.stock.doctype.item_customer_detail.item_customer_detail import ItemCustomerDetail
68: from erpnext.stock.doctype.item_default.item_default import ItemDefault
69: from erpnext.stock.doctype.item_reorder.item_reorder import ItemReorder
70: from erpnext.stock.doctype.item_supplier.item_supplier import ItemSupplier
71: from erpnext.stock.doctype.item_tax.item_tax import ItemTax
72: from erpnext.stock.doctype.item_variant_attribute.item_variant_attribute import ItemVariantAttribute
73: from erpnext.stock.doctype.uom_conversion_detail.uom_conversion_detail import UOMConversionDetail
180: from erpnext.setup.doctype.brand.brand import get_brand_defaults
181: from erpnext.setup.doctype.item_group.item_group import get_item_group_defaults
298: erpnext.get_company_currency(company) if company else erpnext.get_default_currency()
347: from erpnext.stock.doctype.stock_entry.stock_entry_utils import make_stock_entry
580: barcode_type = convert_erpnext_to_barcodenumber(
793: from erpnext.stock.stock_balance import repost_stock
924: "erpnext.stock.doctype.item.item.update_variants",
1297: def convert_erpnext_to_barcodenumber(erpnext_number, barcode):
1298: if erpnext_number == "EAN":
1307: return erpnext_number
1311: if erpnext_number in convert:
1312: return convert[erpnext_number]
1314: return erpnext_number
1453: from erpnext.stock.utils import get_or_make_bin
1676: from erpnext.assets.doctype.asset.asset import get_asset_naming_series
1683: from erpnext.stock.doctype.warehouse.warehouse import get_child_warehouses
```

### `gm_item_group/gm_item_group.js` (2)

```
35: query: "erpnext.controllers.queries.get_expense_account",
46: query: "erpnext.controllers.queries.get_income_account",
```

### `gm_item_group/gm_item_group.py` (3)

```
20: from erpnext.stock.doctype.item_default.item_default import ItemDefault
21: from erpnext.stock.doctype.item_tax.item_tax import ItemTax
72: from erpnext.stock.doctype.item.item import validate_item_defaults
```

### `gm_project/gm_project.js` (5)

```
32: query: "erpnext.projects.doctype.project.project.get_users_for_project",
117: "erpnext.projects.doctype.project.project.create_kanban_board_if_not_exists",
134: method: "erpnext.projects.doctype.project.project.update_costing_and_billing",
180: .xcall("erpnext.projects.doctype.project.project.create_duplicate_project", {
196: .xcall("erpnext.projects.doctype.project.project.set_project_status", {
```

### `gm_project/gm_project.py` (6)

```
28: from erpnext import get_default_company
29: from erpnext.controllers.queries import get_filters_cond
30: from erpnext.controllers.website_list_for_contact import get_customers_suppliers
31: from erpnext.setup.doctype.holiday_list.holiday_list import is_holiday
49: from erpnext.projects.doctype.project_user.project_user import ProjectUser
590: from erpnext.controllers.website_list_for_contact import get_list_context
```

### `gm_quotation/gm_quotation.js` (15)

```
6: erpnext.accounts.taxes.setup_tax_validations("Sales Taxes and Charges Template");
7: erpnext.accounts.taxes.setup_tax_filters("Sales Taxes and Charges");
8: erpnext.pre_sales.set_as_lost("GM Quotation");
9: erpnext.sales_common.setup_selling_controller();
49: erpnext.set_unit_price_items_note(frm);
77: erpnext.selling.QuotationController = class QuotationController extends erpnext.selling.SellingController {
86: erpnext.utils.get_party_details(this.frm, null, null, function () {
128: erpnext.utils.update_child_items({
147: erpnext.utils.map_current_doc({
148: method: "erpnext.crm.doctype.opportunity.opportunity.make_quotation",
189: method: "erpnext.selling.doctype.quotation.quotation.make_sales_order",
202: return { query: "erpnext.controllers.queries.lead_query" };
256: method: "erpnext.crm.doctype.lead.lead.get_lead_details",
356: method: "erpnext.selling.doctype.quotation.quotation.make_sales_order",
383: cur_frm.script_manager.make(erpnext.selling.QuotationController);
```

### `gm_quotation/gm_quotation.py` (16)

```
12: from erpnext.accounts.doctype.pricing_rule.utils import validate_coupon_code
13: from erpnext.controllers.mapper import get_qty_already_mapped
14: from erpnext.controllers.selling_controller import SellingController
15: from erpnext.manufacturing.doctype.blanket_order.blanket_order import validate_against_blanket_order
29: from erpnext.accounts.doctype.payment_schedule.payment_schedule import PaymentSchedule
30: from erpnext.accounts.doctype.pricing_rule_detail.pricing_rule_detail import PricingRuleDetail
31: from erpnext.accounts.doctype.sales_taxes_and_charges.sales_taxes_and_charges import (
34: from erpnext.crm.doctype.competitor_detail.competitor_detail import CompetitorDetail
35: from erpnext.selling.doctype.quotation_item.quotation_item import QuotationItem
36: from erpnext.setup.doctype.quotation_lost_reason_detail.quotation_lost_reason_detail import (
39: from erpnext.stock.doctype.packed_item.packed_item import PackedItem
154: from erpnext.stock.doctype.packed_item.packed_item import make_packing_list
343: from erpnext.crm.utils import copy_comments, link_communications
384: from erpnext.controllers.website_list_for_contact import get_list_context
674: from erpnext.crm.doctype.lead.lead import _make_customer
687: from erpnext.crm.doctype.prospect.prospect import make_customer as make_customer_from_prospect
```

### `gm_quotation/gm_quotation_list.js` (2)

```
17: erpnext.bulk_transaction_processing.create(listview, "GM Quotation", "Sales Order");
23: erpnext.bulk_transaction_processing.create(listview, "GM Quotation", "Sales Invoice");
```

### `gm_task/gm_task.js` (4)

```
4: frappe.provide("erpnext.projects");
12: method: "erpnext.projects.doctype.task.task.make_timesheet",
21: query: "erpnext.controllers.queries.get_project_name",
51: method: "erpnext.projects.doctype.task.task.check_if_child_exists",
```

### `gm_task/gm_task.py` (3)

```
15: from erpnext import require_permission
35: from erpnext.projects.doctype.task_depends_on.task_depends_on import TaskDependsOn
505: from erpnext.controllers.queries import get_match_cond
```

### `gm_task/gm_task_list.js` (1)

```
14: var method = "erpnext.projects.doctype.task.task.set_multiple_status";
```

### `gm_task/gm_task_tree.js` (3)

```
4: get_tree_nodes: "erpnext.projects.doctype.task.task.get_children",
5: add_tree_node: "erpnext.projects.doctype.task.task.add_node",
73: method: "erpnext.projects.doctype.task.task.add_multiple_tasks",
```

### `gm_timesheet/gm_timesheet.js` (8)

```
6: frappe.require("/assets/erpnext/js/projects/timer.js");
71: erpnext.timesheet.timer(frm, row);
85: erpnext.timesheet.timer(frm, row, timestamp);
91: erpnext.timesheet.timer(frm);
131: method: "erpnext.setup.utils.get_exchange_rate",
235: method: "erpnext.projects.doctype.timesheet.timesheet.make_sales_invoice",
264: method: "erpnext.projects.doctype.timesheet.timesheet.get_activity_cost",
352: method: "erpnext.projects.doctype.timesheet.timesheet.get_activity_cost",
```

### `gm_timesheet/gm_timesheet.py` (5)

```
23: from erpnext import _refuse, require_permission
24: from erpnext.controllers.queries import get_match_cond
25: from erpnext.setup.utils import get_exchange_rate
45: from erpnext.projects.doctype.timesheet_detail.timesheet_detail import TimesheetDetail
700: from erpnext.controllers.website_list_for_contact import get_parents_for_user
```

### `gm_timesheet/gm_timesheet_calendar.js` (1)

```
31: get_events_method: "erpnext.projects.doctype.timesheet.timesheet.get_events",
```

### `gm_warehouse/gm_warehouse.js` (1)

```
98: method: "erpnext.stock.doctype.warehouse.warehouse.convert_to_group_or_ledger",
```

### `gm_warehouse/gm_warehouse.py` (1)

```
11: from erpnext.stock import get_warehouse_account, get_warehouse_account_map
```

### `gm_warehouse/gm_warehouse_tree.js` (4)

```
2: get_tree_nodes: "erpnext.stock.doctype.warehouse.warehouse.get_children",
3: add_tree_node: "erpnext.stock.doctype.warehouse.warehouse.add_node",
10: options: erpnext.utils.get_tree_options("company"),
12: default: erpnext.utils.get_tree_default("company"),
```

## 3. Nombres ERPNext de los otros doctypes clonados que siguen en el código

Solo se han renombrado las referencias de cada doctype a sí mismo. Estas apuntan a otro clon y habrá que pasarlas a su nombre GM (o quitarlas):

```
gm_task/gm_task.js:69: [Project] frm.doc.project && frappe.model.remove_from_locals("Project", frm.doc.project);
gm_task/gm_task.py:134: [Project] "Project", self.project, ["expected_start_date", "expected_end_date"]
gm_task/gm_task.py:148: [Project] get_link_to_form("Project", self.project),
gm_task/gm_task.py:159: [Project] get_link_to_form("Project", self.project),
gm_task/gm_task.py:290: [Project] require_permission("Project", project, "select")
gm_task/gm_task.py:365: [Project] frappe.get_cached_doc("Project", self.project).update_project()
gm_task/gm_task.py:370: [Project] frappe.get_cached_doc("Project", previous_project).update_project()
gm_task/gm_task.py:439: [Project] or frappe.has_permission("Project", "write", doc=self.project)
gm_task/gm_task_calendar.js:18: [Project] options: "Project",
gm_task/gm_task_list.js:47: [Project] href="${frappe.utils.get_form_link("Project", task.project)}">
gm_task/gm_task_tree.js:10: [Project] options: "Project",
gm_timesheet/gm_timesheet.py:205: [Project] project_doc = frappe.get_doc("Project", project)
gm_timesheet/gm_timesheet.py:268: [Project] require_permission("Project", project, "select")
gm_timesheet/gm_timesheet.py:417: [Project] allowed_projects = frappe.get_list("Project", pluck="name")
gm_timesheet/gm_timesheet.py:709: [Project] projects = frappe.get_all("Project", filters={"customer": ["in", customers]}, pluck="name")
gm_timesheet/gm_timesheet_calendar.js:21: [Project] options: "Project",
gm_company/gm_company.py:743: [Employee] for doctype in ("BOM", "Employee"):
gm_timesheet/gm_timesheet.js:455: [Employee] frappe.db.get_value("Employee", options, fields).then(({ message }) => {
gm_timesheet/gm_timesheet.py:152: [Employee] self.user = frappe.db.get_value("Employee", self.employee, "user_id") if self.employee else self.owner
gm_timesheet/gm_timesheet.py:624: [Employee] if not frappe.has_permission("Employee", "select", doc=employee) and not frappe.has_permission(
gm_timesheet/gm_timesheet.py:625: [Employee] "Employee", "read", doc=employee
gm_timesheet/gm_timesheet_calendar.js:27: [Employee] options: "Employee",
gm_delivery_note/gm_delivery_note.js:218: [Customer] options: "Customer",
gm_delivery_note/gm_delivery_note.js:497: [Customer] description: __("This field is used to set the 'Customer'."),
gm_delivery_note/gm_delivery_note.py:1314: [Customer] "Customer",
gm_delivery_note/gm_delivery_note.py:1484: [Customer] contact_person = source.contact_person or get_default_contact("Customer", source.customer)
gm_delivery_note/gm_delivery_note.py:1680: [Customer] source_doc.shipping_address, "Customer", details.get("party")
gm_delivery_note/gm_delivery_note.py:1686: [Customer] source_doc.shipping_address, "Customer", details.get("party")
gm_delivery_note/gm_delivery_note.py:1693: [Customer] party_type="Customer",
gm_item/gm_item.js:332: [Customer] frappe.model.with_doc("Customer", row.customer_name, function () {
gm_item/gm_item.js:333: [Customer] var customer = frappe.model.get_doc("Customer", row.customer_name);
gm_quotation/gm_quotation.js:19: [Customer] name: ["in", ["Customer", "Lead", "Prospect"]],
gm_quotation/gm_quotation.js:196: [Customer] if (this.frm.doc.quotation_to == "Customer") {
gm_quotation/gm_quotation.js:197: [Customer] this.frm.set_df_property("party_name", "label", "Customer");
gm_quotation/gm_quotation.py:252: [Customer] if self.party_name and self.quotation_to == "Customer":
gm_quotation/gm_quotation.py:253: [Customer] self.customer_name = frappe.db.get_value("Customer", self.party_name, "customer_name")
gm_quotation/gm_quotation.py:648: [Customer] return frappe.get_doc("Customer", existing_customer)
gm_quotation/gm_quotation.py:663: [Customer] if quotation_to == "Customer":
gm_quotation/gm_quotation.py:670: [Customer] return frappe.db.get_value("Customer", {customer_field: party_name})
gm_quotation/gm_quotation_list.js:9: [Customer] name: ["in", ["Customer", "Lead"]],
gm_timesheet/gm_timesheet.js:221: [Customer] options: "Customer",
gm_timesheet/gm_timesheet.py:578: [Customer] default_price_list = frappe.get_value("Customer", customer, "default_price_list")
gm_timesheet/gm_timesheet.py:702: [Customer] customers = get_parents_for_user("Customer") if is_website_user() else []
gm_customer/gm_customer.py:66: [Company] customer_type: DF.Literal["Company", "Individual", "Partnership"]
gm_customer/gm_customer.py:887: [Company] credit_limit = flt(frappe.get_cached_value("Company", company, "credit_limit"))
gm_delivery_note/gm_delivery_note.py:1631: [Company] source_doc.dispatch_address_name, "Company", details.get("company")
gm_delivery_note/gm_delivery_note.py:1640: [Company] source_doc.shipping_address_name, "Company", details.get("company")
gm_delivery_note/gm_delivery_note.py:1649: [Company] source_doc.customer_address, "Company", details.get("company")
gm_delivery_note/gm_delivery_note.py:1674: [Company] source_doc.supplier_address, "Company", details.get("company")
gm_employee/gm_employee.js:109: [Company] title: "Company",
gm_employee/gm_employee.py:119: [Company] remove_user_permission("Company", self.company, self.user_id, ignore_permissions=True)
gm_employee/gm_employee.py:122: [Company] add_user_permission("Company", self.company, self.user_id, ignore_permissions=True)
gm_employee/gm_employee.py:333: [Company] holiday_list = frappe.get_cached_value("Company", company, "default_holiday_list")
gm_project/gm_project.py:178: [Company] "Company", self.company, "default_holiday_list"
gm_project/gm_project.py:950: [Company] company = get_default_company() or frappe.get_all("Company")[0].name
gm_project/gm_project.py:952: [Company] holiday_list = frappe.get_cached_value("Company", company, "default_holiday_list")
gm_warehouse/gm_warehouse.py:48: [Company] suffix = " - " + frappe.get_cached_value("Company", self.company, "abbr")
gm_warehouse/gm_warehouse.py:57: [Company] if self.company and cint(frappe.db.get_value("Company", self.company, "enable_perpetual_inventory")):
gm_warehouse/gm_warehouse.py:184: [Company] or not frappe.get_cached_value("Company", self.company, "enable_perpetual_inventory")
gm_delivery_note/gm_delivery_note.js:503: [Item] __("This table is used to set details about the 'Item', 'Qty', 'Basic Rate', etc.") +
gm_delivery_note/gm_delivery_note.py:514: [Item] if not d["warehouse"] and frappe.get_cached_value("Item", d["item_code"], "is_stock_item") == 1:
gm_item_group/gm_item_group.js:106: [Item] frappe.set_route("List", "Item", { item_group: frm.doc.name });
gm_item_group/gm_item_group.py:91: [Item] item = frappe.get_cached_doc("Item", item)
gm_project/gm_project.py:401: [Item] item = qb.DocType("Item")
gm_quotation/gm_quotation.js:287: [Item] options: "Item",
gm_timesheet/gm_timesheet.js:212: [Item] options: "Item",
gm_uom/gm_uom.py:41: [Item] filters={"parenttype": "Item", "uom": ["in", [old_name, new_name]]},
gm_item/gm_item.js:1055: [Item Group] title: "Item Group",
gm_item/gm_item.py:183: [Item Group] group_rows = frappe.get_cached_doc("Item Group", self.item_group).item_group_defaults
gm_item/gm_item.py:866: [Item Group] "parenttype": "Item Group",
gm_company/gm_company.py:368: [Warehouse] "Warehouse",
gm_company/gm_company.py:378: [Warehouse] "doctype": "Warehouse",
gm_company/gm_company.py:748: [Warehouse] warehouses = frappe.get_all("Warehouse", filters={"company": self.name}, pluck="name")
gm_company/gm_company.py:763: [Warehouse] frappe.db.delete("Warehouse", {"company": self.name})
gm_delivery_note/gm_delivery_note.js:29: [Warehouse] erpnext.queries.setup_queries(frm, "Warehouse", function () {
gm_item/gm_item.py:357: [Warehouse] warehouse_company = frappe.db.get_value("Warehouse", default_warehouse, "company")
gm_item/gm_item.py:361: [Warehouse] "Warehouse", {"warehouse_name": _("Stores"), "company": default.company}
gm_item/gm_item.py:903: [Warehouse] "Warehouse", {"name": defaults.default_warehouse, "company": defaults.company}
gm_item/gm_item.py:1655: [Warehouse] if df.options in ("Warehouse", "Cost Center", "Account")
gm_company/gm_company.py:139: [Delivery Note] "Delivery Note",
gm_customer/gm_customer.py:733: [Delivery Note] DeliveryNote = frappe.qb.DocType("Delivery Note")
gm_item/gm_item.js:6: [Delivery Note] const SALES_DOCTYPES = ["Quotation", "Sales Order", "Delivery Note", "Sales Invoice"];
gm_item/gm_item.js:54: [Delivery Note] "Delivery Note": () => {
gm_item/gm_item.js:55: [Delivery Note] open_form(frm, "Delivery Note", "Delivery Note Item", "items");
gm_project/gm_project.py:33: [Delivery Note] CONSUMPTION_VOUCHER_TYPES = ("Stock Entry", "Delivery Note", "Sales Invoice")
gm_project/gm_project.js:7: [Timesheet] open_form(frm, "Timesheet", "Timesheet Detail", "time_logs");
gm_project/gm_project_timesheet.js:12: [Timesheet] return frappe.tests.make("Timesheet", [
gm_task/gm_task.py:568: [Timesheet] {"GM Task": {"doctype": "Timesheet"}},
gm_timesheet/gm_timesheet.py:225: [Activity Type] if data.activity_type and frappe.get_cached_value("Activity Type", data.activity_type, "disabled"):
gm_timesheet/gm_timesheet.py:618: [Activity Type] if not frappe.has_permission("Activity Type", "select", doc=activity_type) and not frappe.has_permission(
gm_timesheet/gm_timesheet.py:619: [Activity Type] "Activity Type", "read", doc=activity_type
gm_timesheet/gm_timesheet.py:648: [Activity Type] "Activity Type",
gm_project/gm_project.js:100: [Task] if (frappe.model.can_read("Task")) {
gm_project/gm_project.js:107: [Task] frappe.set_route("List", "Task", "Gantt");
gm_project/gm_project.js:123: [Task] frappe.set_route("List", "Task", "Kanban", r.message);
gm_project/gm_project.py:125: [Task] if self.project_template and not frappe.db.get_all("Task", dict(project=self.name), limit=1):
gm_project/gm_project.py:140: [Task] template_task_details = frappe.get_doc("Task", task.task)
gm_project/gm_project.py:150: [Task] doctype="Task",
gm_project/gm_project.py:186: [Task] template_task = frappe.get_doc("Task", project_task.template_task)
gm_project/gm_project.py:279: [Task] len(frappe.get_all("Task", dict(project=self.name))) == 0
gm_project/gm_project.py:291: [Task] total = frappe.db.count("Task", dict(project=self.name))
gm_project/gm_project.py:333: [Task] "Task", filters={"project": self.name}, fields=["status", "progress", "task_weight"]
gm_project/gm_project.py:733: [Task] frappe.get_doc("Task", name)
gm_project/gm_project.py:734: [Task] for name in frappe.get_all("Task", filters={"project": source_project}, order_by="lft", pluck="name")
gm_project/gm_project.py:749: [Task] task = frappe.get_doc("Task", copied_names[source_task.name])
gm_project/gm_project.py:900: [Task] return quick_kanban_board("Task", board_name, "status", project.name).name
gm_project/gm_project.py:905: [Task] "Kanban Board", filters={"reference_doctype": "Task"}, fields=["name", "filters"]
gm_project/gm_project.py:924: [Task] task = frappe.get_doc("Task", task_name)
gm_project/gm_project.py:935: [Task] tasks = frappe.get_all("Task", filters={"project": project, "status": ["!=", status]}, pluck="name")
gm_project/gm_project.py:941: [Task] "Task Depends On", filters={"parenttype": "Task", "parent": ["in", tasks]}, fields=["parent", "task"]
gm_project/gm_project_timesheet.js:9: [Task] () => frappe.db.get_value("Task", { subject: title }, "name"),
gm_timesheet/gm_timesheet.js:294: [Task] frappe.db.get_value("Task", row.task, "project", (r) => {
gm_timesheet/gm_timesheet.py:196: [Task] task = frappe.get_doc("Task", data.task)
gm_timesheet/gm_timesheet.py:261: [Task] for project in frappe.get_all("Task", filters={"name": ["in", list(tasks)]}, pluck="project")
gm_timesheet/gm_timesheet.py:266: [Task] require_permission("Task", task, "select")
gm_timesheet/gm_timesheet.py:276: [Task] data.project = data.project or frappe.db.get_value("Task", data.task, "project")
gm_company/gm_company.py:141: [Quotation] "Quotation",
gm_customer/gm_customer.py:351: [Quotation] for doctype, party_type_field in (("Quotation", "quotation_to"), ("Opportunity", "opportunity_from")):
gm_customer/gm_customer.py:524: [Quotation] {"GM Customer": {"doctype": "Quotation", "field_map": {"name": "party_name"}}},
gm_item/gm_item.js:6: [Quotation] const SALES_DOCTYPES = ["Quotation", "Sales Order", "Delivery Note", "Sales Invoice"];
gm_item/gm_item.js:49: [Quotation] open_form(frm, "Quotation", "Quotation Item", "items");
gm_project/gm_project.js:7: [Timesheet Detail] open_form(frm, "Timesheet", "Timesheet Detail", "time_logs");
gm_project/gm_project.py:347: [Timesheet Detail] TimesheetDetail = frappe.qb.DocType("Timesheet Detail")
gm_project/gm_project.py:529: [Timesheet Detail] timesheet_detail = frappe.qb.DocType("Timesheet Detail")
gm_timesheet/gm_timesheet.js:286: [Timesheet Detail] frappe.ui.form.on("Timesheet Detail", {
gm_timesheet/gm_timesheet.py:301: [Timesheet Detail] timelog = frappe.qb.DocType("Timesheet Detail")
gm_timesheet/gm_timesheet.py:413: [Timesheet Detail] tsd = frappe.qb.DocType("Timesheet Detail")
gm_timesheet/gm_timesheet.py:470: [Timesheet Detail] ts_detail = frappe.qb.DocType("Timesheet Detail")
gm_timesheet/gm_timesheet.py:509: [Timesheet Detail] tsd = frappe.qb.DocType("Timesheet Detail")
gm_timesheet/gm_timesheet.py:715: [Timesheet Detail] child_table = frappe.qb.DocType("Timesheet Detail")
gm_item/gm_item.js:49: [Quotation Item] open_form(frm, "Quotation", "Quotation Item", "items");
gm_quotation/gm_quotation.js:386: [Quotation Item] "Quotation Item",
gm_quotation/gm_quotation.js:394: [Quotation Item] frappe.ui.form.on("Quotation Item", "stock_balance", function (frm, cdt, cdn) {
gm_quotation/gm_quotation.py:515: [Quotation Item] "Quotation Item": {
gm_quotation/gm_quotation.py:575: [Quotation Item] "Quotation Item",
gm_quotation/gm_quotation.py:622: [Quotation Item] "Quotation Item": {
gm_quotation/gm_quotation.py:717: [Quotation Item] "Quotation Item",
```
