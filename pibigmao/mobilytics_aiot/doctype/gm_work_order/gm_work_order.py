# Copyright (c) 2024, pibiCo and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime
from email.utils import parsedate_to_datetime
from frappe import get_doc, _, msgprint, throw, enqueue
import re

class GMWorkOrder(Document):

  def validate(self):
    self.calculate_total_men_hours()

  def calculate_total_men_hours(self):
    # Summing up the sales_qty (man-hours) only for rows with activity_type 'HN'
    total_sales_qty = sum(
      [float(row.sales_qty) for row in self.workers_assigned if row.activity_type == 'HN' and row.sales_qty]
    )
    
    # Set the total man-hours to the duration field
    self.duration = round(total_sales_qty, 2) if total_sales_qty > 0 else 0

  def before_insert(self):
    # Check if this is a duplicate entry
    if self.is_new() and self.work_order_number:
        # Clear the existing work_order_number if it's a new doc (including duplicates)
        self.work_order_number = None
    
    # Now generate new work_order_number
    if not self.work_order_number:
        if self.maintenance_type:
            abbreviation = frappe.db.get_value('GM Maintenance Type', self.maintenance_type, 'abbreviation')
            if abbreviation:
                self.work_order_number = self.generate_work_order_number(abbreviation)  
  
  def generate_work_order_number(self, abbreviation):
    existing_numbers = frappe.get_all(
        'GM Work Order',
        filters={'work_order_number': ('like', f'{abbreviation}%')},
        fields=['work_order_number'],
        order_by='name desc'
    )
    
    next_number = 1
    if existing_numbers:
        numbers = []
        for num in existing_numbers:
            # Extract only the numeric part after abbreviation
            match = re.match(r'^\d+', num.work_order_number.replace(abbreviation, ''))
            numbers.append(int(match.group(0)) if match else 0)
        if numbers:
            next_number = max(numbers) + 1
    
    formatted_number = f"{next_number:09d}"
    return f"{abbreviation}{formatted_number}"

  def on_update(self):
    # Check if the responsible field has changed
    if self.has_value_changed('responsible'):
      self.send_responsible_email()

  def send_responsible_email(self):
    if self.responsible:
      # Fetch the employee linked to GM Worker
      employee = frappe.db.get_value('GM Worker', self.responsible, 'employee')
      if employee:
        # Fetch the user_id from Employee
        user_id = frappe.db.get_value('GM Employee', employee, 'user_id')
        if user_id:
          recipient = frappe.db.get_value('User', user_id, 'email')
          if recipient:
            # Compose and send the email
            subject = f"Nueva Orden de Trabajo {self.name} asignada"
            message = f"""
              <p>Estimado {self.responsible},</p>
              <p>Se te ha asignado la Orden de Trabajo <strong>{self.name}</strong>.</p>
              <p>Por favor, revisa los detalles del trabajo:</p>
              <ul>
                <li><strong>Descripción del trabajo:</strong> {self.work_description or 'No disponible'}</li>
                <li><strong>Fecha de asignación:</strong> {self.start_intervention}</li>
                <li><strong>Obra:</strong> {self.project_name}</li>
                <li><strong>Lugar:</strong> {self.address}</li>
              </ul>
              <p>Accede al sistema para más detalles y seguimiento.</p>
              <a href='/app/mobilytics-aiot?docname={self.name}'>{self.name}</a>
              <p>Saludos,</p>
              <p>Equipo Mobilytics i-lanza</p>
            """

            # Prepare arguments for create_communication
            communication_args = {
              'subject': subject,
              'from': frappe.session.user,
              'to': recipient,
              'cc': '',  # Add CC if needed
              'bcc': '',  # Add BCC if needed
              'date': frappe.utils.now_datetime().strftime('%Y-%m-%d %H:%M:%S'),
              'body': message,
              'contact_doctype': self.doctype,
              'contact': self.name,
              'contact_owner': self.owner
            }

            # Call create_communication and send the email
            create_communication(frappe.as_json(communication_args))

@frappe.whitelist()
def create_communication(args):
  args = frappe.parse_json(args)

  # Create the communication document
  communication = frappe.get_doc({
    'doctype': 'Communication',
    'subject': args.get('subject'),
    'sender': args.get('from'),
    'recipients': args.get('to'),
    'cc': args.get('cc'),
    'bcc': args.get('bcc'),
    'communication_date': args.get('date'),
    'content': args.get('body'),
    'communication_medium': 'Email',
    'reference_doctype': args.get('contact_doctype'),
    'reference_name': args.get('contact'),
    'reference_owner': args.get('contact_owner'),
    'communication_type': 'Communication',
    'status': 'Linked',
    'sent_or_received': 'Sent'
  })

  # Insert the communication document
  communication.insert(ignore_permissions=True)

  # Enqueue the email to be sent
  frappe.sendmail(
    recipients=args.get('to'),
    cc=args.get('cc'),
    bcc=args.get('bcc'),
    subject=args.get('subject'),
    message=args.get('body'),
    reference_doctype=args.get('contact_doctype'),
    reference_name=args.get('contact'),
    attachments=None,  # Add any attachments if needed
    delayed=True  # This will enqueue the email
  )

  return communication.as_dict()