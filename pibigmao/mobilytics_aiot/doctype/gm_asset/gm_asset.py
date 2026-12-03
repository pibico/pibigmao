# Copyright (c) 2024, pibiCo and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
import re

class GMAsset(Document):
  def on_update(self):
    self.update_search_index()

  #def before_insert(self):
  #  self.generate_id_asset()

  def update_search_index(self):
    search_terms = []

    for item in self.data_sheet:
      if not item.value in search_terms:
        search_terms.append(item.value)

    # Join the values with commas
    search_index = ', '.join(search_terms)
    
    # Truncate the search index to 140 characters
    if len(search_index) > 140:
      search_index = search_index[:137] + '...'

    # Update the search_index field directly in the database to avoid recursion
    frappe.db.set_value('GM Asset', self.name, 'search_index', search_index)

# Ensure the on_update method is called when the document is updated
def on_doctype_update():
  frappe.db.add_index("GM Asset", ["search_index"])