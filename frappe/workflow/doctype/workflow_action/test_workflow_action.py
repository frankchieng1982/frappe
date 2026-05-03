# Copyright (c) 2021, Frappe Technologies and Contributors
# License: MIT. See LICENSE

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.tests.utils import make_test_records
from frappe.utils import random_string


class TestWorkflowAction(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_test_records("User")
		cls.enterClassContext(cls.enable_safe_exec())

	def setUp(self):
		self.patcher = patch("frappe.attach_print", return_value={})
		self.patcher.start()
		frappe.db.delete("Workflow Action")
		self.workflow = create_todo_workflow()

	def tearDown(self):
		frappe.set_user("Administrator")
		self.patcher.stop()
		if frappe.db.exists("Workflow", "Test ToDo"):
			frappe.delete_doc("Workflow", "Test ToDo")

	def test_get_pending_workflow_actions_basic(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		todo = create_new_todo()
		workflow_actions = frappe.get_all("Workflow Action", fields=["*"])
		self.assertEqual(len(workflow_actions), 1)

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_workflow_actions,
		)

		pending_actions = get_pending_workflow_actions()
		self.assertEqual(len(pending_actions), 1)

		action = pending_actions[0]
		self.assertEqual(action["reference_doctype"], "ToDo")
		self.assertEqual(action["reference_name"], todo.name)
		self.assertEqual(action["workflow_state"], "Pending")
		self.assertIn("doc_title", action)
		self.assertIn("possible_actions", action)
		self.assertIn("form_link", action)

		user.remove_roles("Test Approver", "System Manager")

	def test_get_pending_actions_count(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		create_new_todo()
		create_new_todo()

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_actions_count,
		)

		count = get_pending_actions_count()
		self.assertEqual(count, 2)

		user.remove_roles("Test Approver", "System Manager")

	def test_get_pending_workflow_actions_returns_unique_actions(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		todo = create_new_todo()

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_workflow_actions,
		)

		pending_actions = get_pending_workflow_actions()
		self.assertEqual(len(pending_actions), 1)
		self.assertEqual(pending_actions[0]["reference_name"], todo.name)

		user.remove_roles("Test Approver", "System Manager")

	def test_get_document_info(self):
		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_document_info,
		)

		todo = create_new_todo()

		doc_info = get_document_info("ToDo", todo.name)
		self.assertIn("title", doc_info)
		self.assertIn("owner", doc_info)
		self.assertEqual(doc_info["owner"], frappe.session.user)

	def test_get_pending_workflow_actions_with_possible_actions(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		create_new_todo()

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_workflow_actions,
		)

		pending_actions = get_pending_workflow_actions()
		self.assertEqual(len(pending_actions), 1)

		action = pending_actions[0]
		possible_actions = action["possible_actions"]

		action_names = [a["action"] for a in possible_actions]
		self.assertIn("Approve", action_names)
		self.assertIn("Reject", action_names)

		user.remove_roles("Test Approver", "System Manager")

	def test_pending_approvals_page_api(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		create_new_todo()

		from frappe.desk.page.pending_workflow_actions.pending_workflow_actions import (
			get_pending_actions,
			get_pending_count,
		)

		count = get_pending_count()
		self.assertEqual(count, 1)

		actions = get_pending_actions()
		self.assertEqual(len(actions), 1)
		self.assertEqual(actions[0]["reference_doctype"], "ToDo")

		user.remove_roles("Test Approver", "System Manager")


def create_todo_workflow():
	from frappe.tests.ui_test_helpers import UI_TEST_USER

	if frappe.db.exists("Workflow", "Test ToDo"):
		frappe.delete_doc("Workflow", "Test ToDo")

	TEST_ROLE = "Test Approver"

	if not frappe.db.exists("Role", TEST_ROLE):
		frappe.get_doc(doctype="Role", role_name=TEST_ROLE).insert(ignore_if_duplicate=True)
		if frappe.db.exists("User", UI_TEST_USER):
			frappe.get_doc("User", UI_TEST_USER).add_roles(TEST_ROLE)

	workflow = frappe.new_doc("Workflow")
	workflow.workflow_name = "Test ToDo"
	workflow.document_type = "ToDo"
	workflow.workflow_state_field = "workflow_state"
	workflow.is_active = 1
	workflow.send_email_alert = 1
	workflow.append("states", dict(state="Pending", allow_edit="All"))
	workflow.append(
		"states",
		dict(state="Approved", allow_edit=TEST_ROLE, update_field="status", update_value="Closed"),
	)
	workflow.append("states", dict(state="Rejected", allow_edit=TEST_ROLE))
	workflow.append(
		"transitions",
		dict(
			state="Pending",
			action="Approve",
			next_state="Approved",
			allowed=TEST_ROLE,
			allow_self_approval=1,
		),
	)
	workflow.append(
		"transitions",
		dict(
			state="Pending",
			action="Reject",
			next_state="Rejected",
			allowed=TEST_ROLE,
			allow_self_approval=1,
		),
	)
	workflow.append(
		"transitions",
		dict(state="Rejected", action="Review", next_state="Pending", allowed="All", allow_self_approval=1),
	)
	workflow.insert(ignore_permissions=True)

	return workflow


def create_new_todo():
	return frappe.get_doc(doctype="ToDo", description="workflow " + random_string(10)).insert()
