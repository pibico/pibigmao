# Pendientes del clonado

Generado en la fase 3a (2026-12-04) y actualizado en las fases 3b y 3c (2026-12-04).

- **Fase 3a:** se copiaron los 15 doctypes de ERPNext en `gmao_erpnext/doctype/` con su nombre GM.
- **Fase 3b:** se adaptó el código para que funcione solo con Frappe. No queda ningún import ni llamada a erpnext, y las referencias a otros clones usan su nombre GM. La lista de líneas con erpnext de la 3a (antigua sección 2) y la de nombres ERPNext de otros clones (antigua sección 3) ya están resueltas y se han quitado de este fichero; se pueden consultar en el commit de la fase 3a.
- **Fase 3c:** el resto de pibigmao (doctypes GM de mobilytics, custom fields, utils.py, gm_work_order.py, gm_asset_range.js, gm_asset.js, Custom HTML Blocks y workspaces) apunta a los clones; limpieza aprobada hecha. Detalle en la sección 3.

## 1. Pendientes abiertos

- ~~**`quotation_to` de GM Quotation:** tiene `default: "Customer"` y es el puntero del Dynamic Link `party_name`. Con solo Frappe + pibigmao no existe el doctype "Customer"; habrá que cambiarlo a "GM Customer" (la regla 7 mantiene los Dynamic Links de momento). Lo mismo para los valores de `prevdoc_doctype` en GM Quotation Item.~~ **Resuelto en 3b:** default "GM Customer" en `quotation_to` y `prevdoc_doctype`, y set_query que solo deja GM Customer.
- **Roles de ERPNext en los permisos** de los clones (Sales User, Stock Manager, Projects User, HR User, Accounts User…): Frappe los crea al instalar (`make_module_and_roles`). Decidir si se cambian por GMAO Administrator / GMAO User o se dejan.
- ~~**Orden de instalación:** `check_link_table_options` exige que el doctype del Link ya exista al sincronizar. Comprobarlo en la fase 4 (los clones se enlazan entre sí, por ejemplo GM Company ↔ GM Warehouse).~~ **Resuelto (comprobado en 3c):** al instalar, Frappe importa los DocType con `import_doc`, que pone `ignore_links` e `ignore_validate`, así que `check_link_table_options` no se ejecuta y el orden no importa.
- ~~**Heatmap de GM Project:** `get_timeline_data` en `gm_project.py` consulta `tabTimesheet Detail`; hay que pasarla a `tabGM Timesheet Detail` o quitar el heatmap.~~ **Resuelto en 3b:** `get_timeline_data` lee de GM Timesheet Detail.
- ~~**Campos borrados que el código sigue usando** (items de GM Delivery Note, taxes, price list, cost_center, accounts…): aparecerán al adaptar cada fichero.~~ **Resuelto en 3b** (ver sección 2).
- **Ficheros copiados sin tocar:** `test_records.json` (siguen con los nombres de ERPNext y campos borrados; no hay `test_*.py` que los use), `README.md`, `help.md`, `gm_project_dashboard.html`, `gm_item/templates/*.html` y `gm_delivery_note/patches/` (el patch no está en `patches.txt`, así que no se ejecuta).
- ~~**Fuera de la fase 3a**, según `DECISIONES_CLONADO_pibigmao.md`: pasar los custom fields de Project/Employee a campos normales de GM Project/GM Employee; crear los custom fields gm_position/gm_latitude/gm_longitude sobre Address; cambiar los Link del resto de pibigmao, utils.py, gm_work_order.py, gm_asset_range.js, gm_asset.js, Custom HTML Blocks y workspaces a los nombres GM; la limpieza aprobada.~~ **Resuelto en 3c** (ver sección 3).
- **Roles:** en `gm_employee.py`, "Employee" es un **rol**, no el doctype, y se mantiene así. `update_user` solo lo añade si el rol existe en el site.
- **`set_expired_status` de GM Quotation:** no está programado en `hooks.py` (scheduler).
- **Patch `gm_delivery_note/patches/drop_unused_return_against_index.py`:** no está en `patches.txt`.
- **Campos que siguen en los JSON pero ya no tienen lógica** (por ejemplo `collect_progress` de GM Project, `loyalty_program_tier` de GM Customer, `enable_perpetual_inventory` y el histórico de ventas de GM Company, `total_billed_*`/`per_billed` de GM Timesheet): se pueden quitar del JSON más adelante.
- **Moneda en GM Delivery Note y GM Quotation:** el `collapsible_depends_on` de la sección de moneda compara con `frappe.defaults.get_default("currency")` (antes era `erpnext.get_currency(doc.company)`, la moneda de la compañía).
- **Menciones de erpnext sin efecto:** la `documentation_url` de un campo de `gm_item.json`, el fieldname `erpnext_user` (Section Break) de `gm_employee.json` y un docstring de `gm_employee.py`.
- **Rol "Customer"** (sección 3, punto 7): se crea solo al instalar, con acceso a escritorio. Paco tiene que decidir si se mantiene así o se crea como fixture con otra configuración.
- **Piezas de otra app en el workspace GMAO Settings** (sección 3, punto 7). Los **3 atajos de arriba** siguen en las dos copias del workspace y apuntan a piezas de otra app que no existen en gmao: "Revisión de Actividad Mensual" (URL `/app/aid-revisar-actividad`), "Estado de Partes" (informe "ESTADO DE PARTES") y "Consulta de Partes a Validar (con detalle imputación)" (informe "CONSULTA DE PARTES A VALIDAR"). Se ven en el workspace, pero **fallarán al pulsarlos**. La llamada a `aid_timesheet_detail_from_gm` sigue en el bloque GM Mobilytics AIoT. **Pendiente de Paco:** quitarlos o sustituirlos.
- ~~**Mail Signature** en la tarjeta "Documentos" del workspace GMAO Settings~~ **Quitado (2026-12-09).** En contra de lo que se dijo en el punto 7 de la sección 3, sí rompía algo. Para el Administrator, `Workspace._prepare_item()` (`frappe/desk/desktop.py`) llama a `frappe.get_meta("Mail Signature")`. Como el doctype no existe, lanza `DoesNotExistError`; `@handle_not_exist` lo recoge y `get_links()` devuelve una lista vacía, así que desaparecían **las 4 tarjetas** del workspace. Se quitó de las dos copias (link_count de "Documentos": 7 → 6) y se aplicó con `migrate`. Ahora `get_links()` devuelve las 4 tarjetas.
- **`fetch_from` de `uom` en GM Material Item:** se ha quitado (era "."). Si se quiere que la UOM se rellene sola al elegir el artículo, el valor sería `item.stock_uom`.

## 2. Fase 3b: funcionalidad quitada o adaptada, por doctype

Los `test_records.json` no se han tocado en ningún doctype.

### Ventas: GM Delivery Note, GM Quotation, GM Quotation Item

#### GM Delivery Note
- clase: SellingController -> Document.
- quitados todos los imports de erpnext y los tipos de tablas/campos borrados (items, taxes, packed_items, sales_team, pricing_rules, campaign, cost_center, customer_group, driver, incoterm, inter_company_reference, sales_partner, selling_price_list, shipping_rule, source, tax_category, taxes_and_charges, tc_name, territory, transporter) del bloque auto-generated.
- quitado `form_grid_templates` (items): ya no hay tabla items.
- quitado `__init__`/status_updater y `update_status_updater_args`: actualizaban Sales Order / Sales Invoice / Pick List (no clonados).
- quitado onload/has_unpacked_items, set_actual_qty, update_current_stock, validate_warehouse, validate_reserved_stock, get_reserved_stock_details, validate_against_stock_reservation_entries, set_internal_return_target_warehouse, packing list, serial/batch, stock ledger, GL, repost: lógica de stock/contabilidad de ERPNext sin tabla items.
- quitado so_required, validate_with_previous_doc, validate_references, validate_against_pick_list_items, check_sales_order_on_hold_or_close, check_next_docstatus, cancel_packing_slips, update_pick_list_status, update_billing_status, update_billed_amount_based_on_so, make_return_invoice, check_credit_limit, validate_packed_qty, Authorization Control: dependen de Sales Order/Invoice, Pick List, Packing Slip, Installation Note, Selling Settings (no clonados).
- quitado "Not Installed" por defecto en installation_status: el Select del JSON no tiene opciones.
- quitadas funciones de módulo make_sales_invoice, make_delivery_trip, make_installation_note, make_packing_slip, make_shipment, make_sales_return, make_inter_company_purchase_receipt/transaction y auxiliares (créditos, cantidades facturadas/devueltas, inter-company): crean doctypes no clonados o usan erpnext (make_return_doc). No hay creación de devoluciones (is_return/return_against se pueden rellenar a mano).
- quitado get_list_context (portal): usa erpnext.controllers.website_list_for_contact.
- adaptado: validate_posting_time (reescrito de TransactionBase), validate_proj_cust (ahora con frappe.db.get_value("GM Project")), set_status sencillo (misma tabla de estados de ERPNext: Draft/To Bill/Partially Billed/Completed/Return/Return Issued/Cancelled/Closed según docstatus, per_billed, per_returned, is_return), on_submit/on_cancel solo actualizan estado, update_status + update_delivery_note_status (Cerrar/Reabrir) conservados.
- adaptado before_print: oculta solo campos de cabecera (grand_total, rounded_total, in_words, currency, total) con print_without_amount; quitada la parte de "Delivery Note Item"/taxes.
- JS: quitados erpnext.* (taxes, sales_common, queries, DeliveryNoteController/SellingController, extend_cscript, ledger preview, set_print_hide, unhide_account_head, dimensiones). Quitados botones Get Items From (Sales Order, Pick List), Create (Credit Note, Sales Invoice, Inter Company Purchase Receipt, Shipment, Installation Note, Sales Return, Delivery Trip, Packing Slip), set_query de transporter/driver/expense_account/cost_center/warehouse, handler de "Delivery Note Item": doctypes/campos no clonados o borrados. Conservados: add_fetch tax_id, bloqueo de posting_date/time según set_posting_time, botones Status > Close/Reopen (ruta pibigmao), tour (sin el paso de items).
- list.js: quitado onload (acciones masivas Delivery Trip, Sales Invoice, Packing Slip con erpnext.bulk_transaction_processing). Indicadores conservados.
- patches/drop_unused_return_against_index.py: quitadas de UNUSED_INDEXES las entradas Sales Invoice, Purchase Invoice, Purchase Receipt (no clonados); queda solo GM Delivery Note. (No está registrado en patches.txt; no lo toco.)
- JSON (imprescindible): `collapsible_depends_on` de la sección de moneda usaba `erpnext.get_currency(doc.company)`, que lanza ReferenceError en el navegador y rompe el refresco del formulario cuando hay moneda; cambiado a `frappe.defaults.get_default("currency")`.

#### GM Quotation
- clase: SellingController -> Document. Quitados imports de erpnext y del bloque de tipos los campos borrados (campaign, competitors, coupon_code, customer_group, incoterm, lost_reasons, opportunity, packed_items, payment_schedule, payment_terms_template, pricing_rules, referral_sales_partner, selling_price_list, shipping_rule, source, supplier_quotation, tax_category, taxes, taxes_and_charges, tc_name, territory); items -> DF.Table[GMQuotationItem].
- quitado form_grid_templates (plantilla de grid de ERPNext).
- quitado coupon code, validate_against_blanket_order, make_packing_list, validate_uom_is_integer, has_unit_price_items/alternativas (Selling Settings), get_ordered_status/is_fully_ordered/is_partially_ordered/get_valid_items/get_ordered_items (Sales Order no clonado), update_lead/update_opportunity/carry_forward_communication (Lead/Opportunity/CRM Settings no clonados), print_other_charges (taxes borrado), Authorization Control en on_submit, before_cancel (lost_reasons borrado).
- quitadas funciones de módulo make_sales_order, make_sales_invoice, _make_customer, create_customer_from_lead/prospect, get_existing_customer_name, handle_mandatory_error, validate_quotation_expiry, get_opportunities_of_quotations, get_list_context: doctypes no clonados / erpnext.
- adaptado set_customer_name: solo para quotation_to == "GM Customer" (Lead/Prospect/CRM Deal quitados).
- adaptado set_status: Draft / Open / Cancelled, respetando Lost y Expired. Ya no hay Partially Ordered / Ordered (no hay Sales Order).
- adaptado declare_enquiry_lost: solo pone status Lost y order_lost_reason (las tablas lost_reasons/competitors se borraron).
- adaptado set_expired_status: un frappe.db.set_value con filtros (sin comprobar Sales Order ni Opportunity). No está en hooks (scheduler) — no lo toco.
- añadido cálculo sencillo de importes (calculate_totals en validate): amount = net_amount = qty*rate por fila (base_* con conversion_rate), total_qty, total, net_total, grand_total y base_*. Sin impuestos, descuentos, márgenes, listas de precios ni redondeo (rounded_total/in_words no se calculan).
- JS: quitados erpnext.* (taxes, pre_sales.set_as_lost, sales_common, QuotationController, script_manager.make, utils.get_party_details, apply_price_list, map_current_doc, update_child_items, set_unit_price_items_note). Quitados botones Create > Sales Order, Update Items, Get Items From > Opportunity, diálogo de alternativas, get_lead_details, lógica Lead/Prospect, packed_items/serial_and_batch_bundle, handler "Quotation Item" stock_balance (informe Stock Balance de ERPNext).
- JS conservado/adaptado: set_query quotation_to e items.prevdoc_doctype -> name in ["GM Customer"]; set_label, set_dynamic_field_label, toggle_reqd party_name, dynamic_link y address_query (frappe) para direcciones; valid_till por defecto; botón "Set as Lost" con diálogo sencillo (solo motivo detallado); party_name -> customer_name desde GM Customer; GM Quotation Item: item_code trae item_name/description/stock_uom/uom/item_group de GM Item, qty/rate recalculan amount y totales.
- list.js: filtro quotation_to -> ["GM Customer"]; quitadas acciones masivas Sales Order / Sales Invoice (erpnext.bulk_transaction_processing).
- JSON: quotation_to default "Customer" -> "GM Customer" (regla 5). Imprescindible: collapsible_depends_on de moneda con erpnext.get_currency -> frappe.defaults.get_default("currency") (mismo motivo que en GM Delivery Note).

#### GM Quotation Item
- quitados del bloque de tipos blanket_order, brand, item_tax_template (borrados del JSON).
- JSON: prevdoc_doctype con "default": "GM Customer" (regla 5).

### Stock: GM Item, GM Item Group, GM UOM, GM Warehouse

#### GM UOM
- quitado `before_rename` (comprobación al fusionar UOM): se basaba solo en UOM Conversion Detail (no clonado; la tabla `uoms` ya no existe en GM Item), así que no había nada que adaptar a "GM Item".
- se mantiene `validate_uoms_are_enabled` (lo usa GM Item).

#### GM Item Group
- quitados de los tipos auto-generados `item_group_defaults` y `taxes` (campos borrados) y los imports de erpnext ItemDefault/ItemTax.
- quitado `check_item_tax`: usa la tabla `taxes` (borrada).
- quitado `validate_item_group_defaults`: usa `item_group_defaults` (borrada) y erpnext.validate_item_defaults.
- quitada la función `get_item_group_defaults`: depende de defaults por compañía (Item Default, no clonado).
- quitado `import copy` y `_` (sin uso).
- JS: quitados todos los get_query/set_query de la tabla `item_group_defaults` (cuentas, centros de coste, almacén, `erpnext.controllers.queries.*`).
- JS: `list_route` "Tree/Item Group" -> "Tree/GM Item Group"; botón Items -> `set_route("List", "GM Item", ...)`.
- *_tree.js sin cambios (no tenía métodos erpnext; usa el árbol genérico de Frappe, `nsm_parent_field` viene del JSON).

#### GM Warehouse
- quitado import `erpnext.stock.get_warehouse_account(_map)`.
- tipos: quitados `account` y `warehouse_type` (campos borrados).
- autoname: sufijo " - abbr" adaptado a `frappe.get_cached_value("GM Company", ..., "abbr")` (abbr existe y es reqd en gm_company.json).
- onload: quitada la carga de cuenta para el General Ledger (perpetual inventory); se mantiene `load_address_and_contact`.
- quitados `validate_warehouse_account`, `validate_inventory_account`, `warn_about_multiple_warehouse_account`: cuentas contables / perpetual inventory / Stock Ledger Entry.
- quitado `validate_disable_with_stock`: usa Bin.
- `validate_default_in_transit_warehouse`: quitada la condición `warehouse_type == "Transit"` (campo borrado); se mantiene la comprobación de no-grupo y misma compañía (el mensaje traducible no se cambia).
- `validate_company_change`: quitada la comprobación de SLE/Bin; se mantiene la de almacenes hijos.
- `validate_group_conversion`: quitadas las comprobaciones de SLE, Bin y Item Default; se mantiene la de hijos.
- `on_trash`: quitadas comprobaciones de Bin/SLE, borrado de Bin y `unlink_from_items` (Item Default).
- quitados `get_bin_with_quantity`, `check_if_sle_exists`, `unlink_from_items` (Bin / Stock Ledger Entry / Item Default).
- `convert_to_ledger` / `convert_to_group`: quitadas las comprobaciones de transacciones de stock.
- quitada la función `get_warehouses_based_on_account` (cuentas contables, erpnext.get_warehouse_account_map).
- se mantienen `get_children`, `add_node`, `convert_to_group_or_ledger`, `get_child_warehouses`, `apply_warehouse_filter` (solo Frappe/pypika).
- JS: quitado set_query de `account` y el handler `company` que lo vaciaba; quitado filtro `warehouse_type: "Transit"`; quitados botones "Stock Balance" y "General Ledger" (informes ERPNext); ruta de `convert_to_group_or_ledger` -> pibigmao.
- tree.js: `get_children`/`add_node` -> rutas pibigmao; filtro company pasa de Select con `erpnext.utils.get_tree_options/get_tree_default` a Link a "GM Company" (sin default).

#### GM Item
- quitados imports de erpnext (item_variant, uom, get_exchange_rate, ItemDefault, get_valuation_method) y los de tipos; `validate_uoms_are_enabled` se importa del clon GM UOM (mismo grupo).
- tipos: quitados los campos borrados (asset_category, attributes, barcodes, brand, customer_items, customs_tariff_number, default_bom, default_item_manufacturer, item_defaults, quality_inspection_template, reorder_levels, supplier_items, taxes, uoms).
- quitadas clases de excepción sin uso (DuplicateReorderRows, StockExistsForTemplate, InvalidBarcode); se mantiene DataValidationError.
- quitado `onload` (stock_exists, asset naming series, valuation method, asset_exists): todo stock/activos ERPNext.
- autoname: quitada la generación de código de variante (`make_variant_item_code`, depende de atributos); con "Naming Series" una variante sin item_code también toma la serie.
- quitado `after_insert` (crear Item Price y stock de apertura): Price List / Item Price / Stock Entry no clonados.
- validate: quitados `validate_description` (Stock Settings), `add_default_uom_in_conversion_factor_table`, `validate_conversion_factor`, `validate_uom_conversion_factor`, `validate_removed_uoms_not_in_item_price` (tabla uoms / Item Price), `validate_opening_stock`, `check_for_active_boms` (BOM), `fill_customer_code` (customer_items), `check_item_tax`, `validate_item_tax_net_rate_range` (taxes), `validate_barcode` (barcodes), `validate_warehouse_for_reorder`, `validate_auto_reorder_enabled_in_stock_settings` (reorder_levels), `update_bom_item_desc` (BOM), `validate_attributes_in_variants`, `validate_attributes`, `validate_variant_attributes`, `has_attribute_changes` (tabla attributes / Item Variant Attribute), `validate_stock_exists_for_template_item` (SLE), `update_defaults_from_item_group`, `validate_item_defaults` (Item Default), `cant_change` y `_get_linked_submitted_documents` (documentos ERPNext), `validate_serialized_change_with_bundle` (Serial and Batch Bundle).
- `validate_uom`: queda comprobar UOM habilitada y que la variante use la misma UOM que la plantilla; quitado `check_stock_uom_with_bin` (Bin/SLE).
- `validate_variant`: queda solo "la plantilla tiene has_variants"; quitada la validación por atributos.
- `validate_fixed_asset`: queda solo "activo fijo no puede ser de stock"; quitado asset_category (borrado), SLE y Asset.
- `validate_retain_sample`: quitada la comprobación de Stock Settings; se mantiene la de has_batch_no.
- se mantienen: item_name/descripción por defecto, validate_item_type, validate_naming_series, validate_shelf_life, clear_retain_sample, validate_customer_provided_part, validate_has_variants, validate_variant_based_on_change, old_item_group.
- quitado `on_update` (update_variants -> copy_attributes_to_variant de erpnext / Item Variant Settings; update_item_price -> Item Price).
- `on_trash`: quitado borrado de Bin e Item Price; se mantiene el borrado de variantes.
- `before_rename`/`after_rename`: se mantiene actualizar item_name/item_code y `validate_properties_before_merge`; quitados Product Bundle, Bin, Stock Reconciliation, last purchase rate, repost de stock y retoque de item_wise_tax_detail de Sales/Purchase Taxes.
- quitadas funciones de módulo: convert_erpnext_to_barcodenumber, make_item_price, get_timeline_data (SLE), get_last_purchase_details, get_purchase_voucher_details, rebuild_bin_reservations, check_stock_uom_with_bin, get_item_defaults, set_item_default, get_uom_conv_factor (UOM Conversion Factor), get_item_attribute (Item Attribute Value), update_variants, validate_item_defaults, validate_item_default_company_links, get_asset_naming_series, get_child_warehouses (wrapper erpnext).
- se mantienen: validate_end_of_life, validate_is_stock_item, validate_cancelled_item, get_item_details/_get_item_details (sin defaults por compañía; `company` se acepta y se ignora).
- JS: quitados `frappe.provide("erpnext.item")`, todo `$.extend(erpnext.item, ...)` (queries de item_defaults/taxes/reorder, dashboard de stock, botón precios, diálogos de variantes por atributo/fabricante con erpnext.controllers.item_variant), handlers de "Item Reorder", "Item Customer Detail" y "UOM Conversion Detail" (tablas borradas), handler `valuation_method` (dependía de __onload.stock_exists), botones Stock Balance/Ledger/Projected Qty, Item Variant Settings, Variant Details Report, crear variantes, `erpnext.toggle_naming_series`, add_fetch de attribute/tax_type, read_only por stock_exists/asset_exists, toggle de standard_rate por Item Price.
- JS: `make_methods` reducido a "GM Quotation" (GM Quotation Item, tabla `items`); quitados Sales Order, Delivery Note (su hija no está clonada), facturas, compras, Material Request, Stock Entry. `open_form` simplificado (uom = sales_uom o stock_uom).
- JS: `is_fixed_asset` ya no llama a get_asset_naming_series; pone is_stock_item directamente. `weight_to_validate` inlined en validate.
- JS tour: quedan los pasos item_code e item_group; quitados los de stock/fabricación/valoración/precio/item_defaults (describían comportamiento ERPNext que ya no existe).
- gm_item_list.js: quitados los `reports` de stock (Stock Summary/Ledger/Balance/Projected Qty).
- templates/item.html e item_row.html sin cambios (genéricos de Frappe).
- queda en gm_item.json `documentation_url` a docs.frappe.io/erpnext (no se toca el JSON, sin efecto funcional).

### Proyectos: GM Project, GM Task, GM Timesheet, GM Timesheet Detail, GM Project Activity Type

#### GM Project
- adaptado: `Task`/`Timesheet Detail` → `GM Task`/`GM Timesheet Detail` en onload (activity_summary), % completado, progreso de tareas, update_costing, kanban, duplicar, set_project_status.
- conservado: % completado (Manual / Task Completion / Task Progress / Task Weight), validación de estado Completed, fechas reales, horas y costes/facturables a partir de GM Timesheet Detail (enviados), gross margin (cálculo puro), after_rename, duplicar proyecto con tareas, tablero Kanban, Gantt, set_project_status, botón "Update Costing and Billing" (ahora solo recalcula desde partes).
- `get_timeline_data` (heatmap) pasada a `GM Timesheet Detail`; se mantiene `heatmap`/`heatmap_message` en gm_project_dashboard.py.
- quitado copy_from_template / create_task_from_template / calculate_start/end_date / update_if_holiday / dependency_mapping / check_depends_on_value / check_for_parent_tasks: Project Template y Holiday List no clonados; campo project_template borrado.
- quitado set_consumed_material_cost / get_stock_value_consumed / get_stock_entry_additional_costs / update_consumed_material_cost(_for_vouchers) / update_purchase_cost: Stock Ledger Entry, Stock Entry no clonados.
- quitado update_purchase_costing / get_non_stock_purchase_cost / get_capitalised_landed_cost: Purchase Invoice/Order/Receipt no clonados (total_purchase_cost queda con el valor almacenado).
- quitado update_sales_amount / update_billed_amount / get_billed_amount_from_parent/child: Sales Order / Sales Invoice no clonados.
- quitado after_insert (Sales Order + accesos a usuarios) y on_trash (Sales Order).
- quitado send_welcome_email / control_access_for_project_users / get_users_email / get_users_for_project: tabla `users` (Project User) borrada del JSON.
- quitado todo el "collect progress" (hourly_reminder, is_now_between, project_status_update_reminder, daily/twice_daily/weekly_reminder, get_due_project_updates, get_projects_for_collect_progress, send_project_update_email_to_users, collect_project_status, get_uncollected_replies, get_project_update_replies, send_project_status_email_to_users): Project Update no clonado y sin tabla users. Los campos collect_progress/frequency/... siguen en el JSON sin efecto; el handler JS `collect_progress` (rellena subject) se deja.
- quitado update_project_sales_billing: Selling Settings no clonado.
- quitado get_cost_center_name (campo cost_center borrado) y get_holiday_list (Holiday List).
- quitado get_project_list / get_list_context (portal /projects): dependían de erpnext.controllers.website_list_for_contact y plantilla de ERPNext.
- set_project_status: get_tasks_in_dependency_order (Task Depends On, no clonado) sustituido por orden `lft desc` (hijas antes que padres).
- create_duplicate_project/copy_tasks: quitada la copia de project_template y de depends_on (no existen).
- JS: quitados make_methods de Purchase Order/Receipt/Invoice; Timesheet → "GM Timesheet"/"GM Timesheet Detail"; quitadas set_query de users, department, sales_order, cost_center y get_route_options del campo sales_order (campos borrados); quitado add_web_link "/projects" (portal de ERPNext); rutas a GM Task; métodos a pibigmao.
- help.md: quitadas menciones a Purchase Orders/Invoices y consumo de material.
- gm_project_timesheet.js (test QUnit antiguo): "Task"/"Timesheet" → "GM Task"/"GM Timesheet"; sigue siendo un test obsoleto (usa campo `tasks` inexistente), sin efecto.

#### GM Task
- quitado import erpnext.require_permission: check_project_access usa frappe.has_permission("GM Project", "select") y lanza PermissionError.
- quitado todo lo de dependencias (tabla depends_on borrada): update_depends_on, comprobación de dependientes al completar, validate_depends_on_tasks, check_recursion (Task Depends On), reschedule_dependent_tasks, populate_depends_on, remove_from_previous_parent_depends_on, remove_from_parent_depends_on. depends_on_tasks (Code) queda en el JSON sin rellenar.
- quitado set_default_weight: campo `type` (Task Type) borrado.
- quitado get_customer_details: usaba self.customer (no existe) y `tabCustomer`; código muerto.
- quitado has_webform_permission: usaba Project User (no clonado); validate_web_form_project_permission y check_project_access ya no admiten "usuario del proyecto", solo permisos de GM Project.
- validate_dependencies_for_template_task → solo validate_parent_template_task (si is_template).
- adaptado: "Project" → "GM Project" (fechas del proyecto, enlaces, update_project), `tabTimesheet Detail` → `tabGM Timesheet Detail`, `tabProject` → `tabGM Project`, get_match_cond de frappe.desk.reportview, make_timesheet → "GM Timesheet".
- conservado: árbol NestedSet, validaciones de fechas/padre/grupo/proyecto/progreso, cierre de asignaciones, tareas vencidas (set_tasks_as_overdue), get_children/add_node/add_multiple_tasks.
- JS: quitado frappe.provide("erpnext.projects"), add_fetch de type/weight y set_query de depends_on; query de proyecto (erpnext.controllers.queries.get_project_name) sustituida por filtro status not in Completed/Cancelled/On hold; make_methods "GM Timesheet"; rutas de métodos a pibigmao; options "Project" → "GM Project" en árbol/calendario/lista; breadcrumb del árbol "Projects" → "GMAO ERPNext".

#### GM Timesheet
- quitado temporizador: frappe.require de timer.js, botones Start/Resume Timer, llamadas a erpnext.timesheet.timer. (gm_timesheet.css conserva estilos .stopwatch sin uso, inofensivos.)
- quitado facturación: botón/diálogo "Create Sales Invoice" (make_invoice), make_sales_invoice, get_projectwise_timesheet_data, get_timesheet_detail_rate, get_timesheet, get_timesheet_data, ignore_doctypes_on_cancel_all Sales Invoice; en totales y set_status quitado todo lo que usaba sales_invoice (campo borrado) → total_billed_* y per_billed quedan a 0.
- quitado tipo de cambio automático (erpnext get_exchange_rate, JS y Python); exchange_rate queda manual (se sigue usando para los importes base).
- get_activity_cost / _get_activity_cost: quitado Activity Cost (no clonado), empleado y conversión de moneda; ahora devuelve costing_rate/billing_rate por defecto de GM Project Activity Type.
- validate_overlap: quitado Projects Settings (no clonado); se valida siempre el solapamiento por usuario y por empleado (equivale a los valores por defecto de ERPNext).
- quitado _refuse/require_permission de erpnext → helper local `_require_permission` con frappe.has_permission.
- quitado get_timesheets_list / get_list_context (portal): erpnext website_list_for_contact, Sales Invoice, plantilla de ERPNext.
- adaptado: Employee/Task/Project/Activity Type/Timesheet Detail → GM; get_match_cond de frappe.desk.reportview; get_events con `tabGM Timesheet Detail`; calendario con GM Project/GM Employee y método pibigmao; frappe.ui.form.on("GM Timesheet Detail").

#### GM Timesheet Detail
- quitado del bloque de tipos sales_invoice (campo borrado).

#### GM Project Activity Type
- quitado botón "Activity Cost per Employee" (Activity Cost no clonado).

### Maestros: GM Customer, GM Company, GM Employee

#### GM Customer
- clase: TransactionBase -> Document; quitados los imports de erpnext (get_company_currency, accounts.party, website_list_for_contact, price_list, transaction_base) y los imports que ya no se usan.
- tipos auto-generados: quitadas las líneas de campos borrados (accounts, companies, credit_limits, customer_group, default_bank_account, default_price_list, default_sales_partner, industry, lead_name, loyalty_program, market_segment, opportunity_name, payment_terms, portal_users, prospect_name, sales_team, tax_category, tax_withholding_category, territory) y los imports TYPE_CHECKING de erpnext.
- quitado load_dashboard_info / get_dashboard_info en onload: es contabilidad de ERPNext (accounts.party). onload se queda solo con load_address_and_contact.
- quitado after_insert/update_lead_status/link_lead_records/link_address_and_contact/copy_communication/validate_lead_not_converted: Lead/Opportunity/Prospect/CRM no existen.
- quitado validate_party_accounts, validate_currency_for_receivable_payable_and_advance_account, validate_party_currency_before_merging (before_rename): contabilidad/party accounts de ERPNext.
- quitado validate_duplicate_credit_limit_company, validate_credit_limit_on_change, check_credit_limit, send_emails, get_credit_controller_users, get_customer_outstanding, get_sales_order_outstanding, get_credit_limit*, is_sales_order_credit_check_bypassed: límites de crédito (Customer Credit Limit, GL Entry, Sales Order/Invoice, Accounts Settings).
- quitado set_loyalty_program, get_loyalty_programs, get_nested_links y la lógica de loyalty_program_tier en validate: Loyalty Program no existe (el campo loyalty_program_tier queda en el JSON sin lógica).
- quitado validación de total de sales_team: tabla borrada.
- quitado validate_customer_group, check_customer_group_change, update_customer_groups, get_customer_group_details, validate_name_with_customer_group (on_update y before_rename): Customer Group no existe.
- quitado validate_default_bank_account: Bank Account / campo borrado.
- quitado add_role_for_user y link_portal_users_to_contacts: portal users de ERPNext.
- quitado validate_default_price_list_side: Price List no existe.
- quitado make_quotation: mapeaba a Quotation y llamaba set_missing_values/set_other_charges/calculate_taxes_and_totals del controlador de ventas de ERPNext; no se reescribe hacia GM Quotation (lo adapta otro grupo).
- quitado make_opportunity y _set_missing_values: Opportunity no existe.
- quitado en on_trash la reactivación del Lead (`tabLead`).
- adaptado: is_linked_to_self ya no permite enlaces de Lead/Opportunity/Prospect; create_primary_contact ya no mira lead_name.
- adaptado: get_customer_name usaba `tabCustomer` en SQL -> `` `tabGM Customer` ``.
- se conserva: autoname (cust_master_name de Global Defaults; si no existe cae en el autoname del JSON), validate_internal_customer (represents_company -> GM Company), validate_primary_contact_and_address, create_primary_contact/address, on_trash con delete_contact_and_address, after_rename, create_contact (deprecated), make_contact, make_address, get_customer_primary, parse_full_name.
- JS: quitados make_methods (Quotation, Opportunity, Bank Account), add_fetch de lead_name/default_sales_partner, queries de default_price_list/accounts/advance_account/default_bank_account/portal_users/customer_group/territory, trigger loyalty_program, botones Accounts Receivable / Accounting Ledger / Pricing Rule / Get Customer Group Details / Link with Supplier (show_party_link_dialog), set_party_dashboard_indicators, grid de sales_team, validate que limpiaba Lead: todo depende de ERPNext o de campos borrados.
- JS: erpnext.toggle_naming_series inlined (mostrar naming_series solo en docs nuevos); query get_customer_primary -> ruta pibigmao.
- list.js: quitados territory y customer_group de add_fields (campos borrados).

#### GM Company
- quitados imports de erpnext (get_account_currency, validate_terms_and_conditions, setup_taxes_and_charges) y los de frappe que ya no se usan (make_property_setter, make_records, get_root_of, utilidades de fecha…).
- tipos auto-generados: quitadas las líneas de campos que no están en el JSON (cuentas, centros de coste, holiday list, términos, payment_terms, finance book, default_purchase_price_variance_account…).
- quitado check_if_transactions_exist (y su llamada en JS que bloqueaba default_currency): consulta GL Entry, Stock Ledger Entry y doctypes de venta/compra de ERPNext.
- quitado validate_currency: solo servía para bloquear el cambio de moneda con transacciones y para cuentas; ya no tiene efecto.
- quitado validate de términos (validate_terms_and_conditions), validate_default_accounts, is_value_new_or_changed, validate_default_account: contabilidad.
- quitado validate_coa_input, set_chart_of_accounts, create_default_accounts, set_default_accounts, _set_default_account, set_mode_of_payment_account: plan contable / Mode of Payment.
- quitado validate_perpetual_inventory, validate_provisional_account_for_non_stock_items, set_provisional_expense_visibility: inventario perpetuo / Purchase Receipt (los campos siguen en el JSON sin lógica).
- quitado check_country_change, install_country_fixtures, create_default_tax_template: fixtures regionales e impuestos de ERPNext.
- quitado en on_update: cambio de account_currency en Account, creación de cuentas, create_default_warehouses (almacenes por defecto), create_default_cost_center, create_default_departments, impuestos, enable_perpetual_inventory en frappe.local. Se conserva NestedSet.on_update, habilitar la Currency por defecto, rebuild_tree si cambia parent_company y clear_cache.
- quitado en on_trash: comprobación de demo_company (Global Defaults), BOM, borrado de Account/Cost Center/Budget/Party Account/Warehouse/Item Reorder/Mode of Payment Account/Item Default/Department/Tax Withholding Account/Transaction Deletion Record/plantillas de impuestos/Process Deferred Accounting, reset de default_company en Global Defaults y Chart of Accounts Importer, provisional expense. Se conserva validate_if_child_exists, la comprobación de GM Employee con esa compañía, update_nsm y clear_default("company").
- quitado update_company_current_month_sales, update_company_monthly_sales, update_transactions_annual_history, cache_companies_monthly_sales_history, _should_refresh_total_monthly_sales, get_all_transactions_annual_history, get_timeline_data: dependen de Sales Invoice/Sales Order/Issue/Selling Settings (los campos de histórico quedan en el JSON sin lógica; el dashboard no los usa).
- quitado create_transaction_deletion_request: Transaction Deletion Record de ERPNext.
- adaptado: validate_abbr usaba `tabCompany` -> `` `tabGM Company` ``.
- se conserva: validate_abbr, validate_parent_company, check_parent_changed, after_rename (defkey 'GM Company', coherente con las user permissions sobre GM Company), abbreviate, get_name_with_abbr, get_children, add_node, get_default_company_address, get_billing_shipping_address.
- JS: quitados erpnext.company.* (setup_queries de cuentas, set_chart_of_accounts_options, set_custom_query), queries de default_operating_cost_account/default_selling_terms/default_buying_terms, trigger parent_company (rellenaba campos de plan contable) y disbale_coa_fields, trigger country, botones Cost Centers / Chart of Accounts / Sales/Purchase Tax Template / Create Tax Template / Delete Transactions y sus handlers. Se conservan queries de parent_company, default_sales_contact y almacenes (GM Warehouse), abreviatura automática, fecha de inicio, render de direcciones.
- tree.js: rutas get_children/add_node -> pibigmao; breadcrumb "Setup" -> "GMAO ERPNext".
- list.js: breadcrumb "Accounts" -> "GMAO ERPNext" (módulo inexistente sin ERPNext).
- fixtures/: solo tiene __init__.py vacío; nada que adaptar.

#### GM Employee
- quitado import de erpnext.utilities.transaction_base.delete_events: inlined como función de módulo (son ~15 líneas de SQL sobre Event / Event Participants, puro Frappe).
- adaptado: validate_status de erpnext.controllers.status_updater -> comprobación inline con comma_or.
- quitado validación de Department deshabilitado en validate: campo department borrado / Department no existe.
- adaptado: user permissions sobre "Company" -> "GM Company" (add/remove_user_permission de frappe.permissions).
- corregido: el rol "Employee" había quedado como "GM Employee" por el renombrado de 3a (update_user, validate_employee_role, update_user_permissions deprecated). Vuelto a "Employee"; en update_user solo se añade si el Role "Employee" existe (sin ERPNext puede no existir y el save del User fallaría).
- quitado get_holiday_list_for_employee e is_holiday: Holiday List / campo holiday_list borrados.
- quitado deactivate_sales_person (y el trigger status del JS que lo llamaba): Sales Person no existe.
- adaptado: _get_contact_details ya no lee designation ni department (campos borrados) ni devuelve contact_designation/contact_department.
- adaptado: get_children trata "All Companies" o compañía vacía como raíz (`parent not in (company, "All Companies")`), porque el filtro del árbol pasa a ser Link a GM Company.
- se conservan: autoname, validaciones de fechas, email, status Left/reports_to, user_id (existencia, duplicado, acceso admin), update_user, update_user_status, create_user, NestedSet, emails, has_upload_permission, on_doctype_update.
- JS: quitado erpnext.setup.EmployeeController y cur_frm.cscript; sus queries pasan a frm.set_query (reports_to sin erpnext.controllers.queries.employee_query, con filtros simples); erpnext.toggle_naming_series inlined; quitado make_methods Bank Account y query de department; create_user -> ruta pibigmao.
- tree.js: get_tree_nodes -> pibigmao; filtro company de Select con erpnext.utils.get_tree_options/get_tree_default -> Link a GM Company con root_label "All Companies"; breadcrumb "Hr" -> "GMAO ERPNext".
- list.js: quitados branch, department, designation de add_fields (campos borrados).

## 3. Fase 3c: mobilytics apunta a los clones

### Links de los doctypes GM de mobilytics (17)
- GM Asset Range: `customer` → GM Customer, `project` → GM Project.
- GM Data Item, GM Data Type, GM Datasheet Item y GM Reading Item: `uom` → GM UOM.
- GM Material Item: `item` → GM Item, `item_group` → GM Item Group, `uom` → GM UOM.
- GM Worker: `default_warehouse` → GM Warehouse, `company` → GM Company, `employee` → GM Employee.
- GM Asset: `project` → GM Project.
- GM Intervention: `project` → GM Project, `customer` → GM Customer.
- GM Work Order: `project` → GM Project, `delivery_note` → GM Delivery Note.

### Custom fields
- **Pasan a campos normales de GM Project** (y salen de `fixtures/custom_field.json`): `gm_project_code` (tras `naming_series`), `gm_address`, `gm_company` (→ GM Company) y `gm_product_line` (tras `priority`, porque `department` no existe en el clon), y `gm_location_section` y `gm_locations` (tras `column_break_14`, porque `sales_order` no existe en el clon).
- **Pasan a campos normales de GM Employee:** `gm_alias` (tras `date_of_joining`), `gm_short_number` (tras `cell_number`) y `gm_other_mobile`.
- **Se quedan como custom fields sobre File:** `gm_file_description` y `gm_goto_document`.
- **Nuevos custom fields sobre Address** (module GMAO Settings, mismo formato que los existentes): `gm_latitude` (Data, tras `pincode`), `gm_longitude` (Data) y `gm_position` (Geolocation). Los tipos son provisionales.
- **`fetch_from` `address.ai_*` → `address.gm_*`:** GM Location Item `position`, GM Asset `address_location`, GM Work Order `latitude` y `longitude`.

### Código
- `gmao_settings/utils.py`: `parenttype='GM Project'` (2 consultas), User Permission `allow: "GM Customer"` y `get_value('GM Employee', …)`.
- `gm_work_order.py`: `get_value('GM Employee', …)`.
- `gm_asset_range.js`: `get_doc('GM Project', …)`.
- `gm_asset.js`: `address.postal_code` → `address.pincode`.

### Custom HTML Blocks
- Solo cambian las referencias a doctypes: `frappe.db.get_list/get_doc/get_value(…)`, `options:` y `doctype:`.
  - GM Obras: Project (2).
  - GM Mobilytics AIoT: Project, Employee, Item (2), Item Group y UOM.
  - GM Mobilytics Plus: Project (3), Employee (4), Item (2), Item Group, UOM, Activity Type → GM Project Activity Type, Task y Timesheet (3).
  - GM Mobilytics Customer: no tenía referencias a doctypes clonados. Solo tenía el rol "Customer" y la clave de traducción "Customer", que se quedan.
- No se tocan las etiquetas `__()`, los nombres de pestaña (`Timesheet` en Plus), las claves de traducción ni los roles.
- Borrado el bloque "GM Mobilytics Customer_OLD".

### Workspace GMAO Settings (las dos copias: `fixtures/workspace.json` y `gmao_settings/workspace/gmao_settings/gmao_settings.json`)
- `link_to`: Item, UOM, Warehouse, Timesheet, Project, Quotation y Customer → su nombre GM. Las etiquetas no cambian.

### Limpieza
- Borrado el módulo vacío "GMAO Customer" (carpeta `gmao_customer/` y línea de `modules.txt`).
- `gm_material_item.json`: quitado `"fetch_from": "."` de `uom`.
- `hooks.py`: el bloque `user_data_fields` de la plantilla (con `{doctype_1}`…) queda comentado, como en las apps nuevas de Frappe. Activo daba error al borrar datos personales.

### Punto 7: rol "Customer" y piezas de otra app. ¿Rompen la instalación?
Revisado en el código de Frappe 15:
- **Rol "Customer"** (permisos de GM Work Order y GM Inspection Log y roles del bloque GM Mobilytics Customer): **no rompe nada**.
  - Al sincronizar GM Work Order, `DocType.on_update` llama a `make_module_and_roles`, que crea los roles que falten (con `desk_access = 1`).
  - El bloque se importa como fixture con `ignore_links`.
  - **No se ha creado fixture.**
- **Workspace (Mail Signature, informes "CONSULTA DE PARTES A VALIDAR" y "ESTADO DE PARTES", URL `/app/aid-revisar-actividad`):** **no rompen nada**.
  - **Instalación:** el workspace del módulo se importa con `import_doc` (`ignore_links` + `ignore_validate`), y el fixture también con `ignore_links`. `Workspace.validate` solo hace `frappe.get_value("Report", …)`, que devuelve None si el informe no existe.
  - **Uso:** `desk/desktop.py` oculta los enlaces y los atajos que el usuario no puede ver. El Administrator sí los ve, y fallan al hacer clic. **Se dejan.**
- **`aid_timesheet_detail_from_gm`** (bloque GM Mobilytics AIoT): es un `frappe.call` en el navegador. Solo falla al usarlo, nunca al instalar. **Se deja.**
