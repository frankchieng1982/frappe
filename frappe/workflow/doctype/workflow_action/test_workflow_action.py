# Copyright (c) 2021, Frappe Technologies and Contributors
# License: MIT. See LICENSE

from unittest.mock import patch, MagicMock, PropertyMock

import frappe
from frappe.tests import IntegrationTestCase
from frappe.tests.utils import make_test_records
from frappe.utils import random_string


class TestPendingApprovalsIntegration(IntegrationTestCase):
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

	def test_notification_routes_to_pending_approvals_page(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		create_new_todo()

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_actions_count,
		)

		count = get_pending_actions_count()
		self.assertEqual(count, 1)

		user.remove_roles("Test Approver", "System Manager")

	def test_pending_approvals_page_api_returns_valid_data(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		todo = create_new_todo()

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_workflow_actions,
		)

		actions = get_pending_workflow_actions()
		self.assertEqual(len(actions), 1)

		action = actions[0]
		self.assertEqual(action["reference_doctype"], "ToDo")
		self.assertEqual(action["reference_name"], todo.name)
		self.assertIn("doc_title", action)
		self.assertIn("workflow_state", action)
		self.assertIn("possible_actions", action)
		self.assertIn("form_link", action)

		action_names = [a["action"] for a in action["possible_actions"]]
		self.assertIn("Approve", action_names)
		self.assertIn("Reject", action_names)

		user.remove_roles("Test Approver", "System Manager")

	def test_workflow_action_execution_changes_state(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		todo = create_new_todo()

		todo.reload()
		self.assertEqual(todo.workflow_state, "Pending")

		from frappe.model.workflow import apply_workflow
		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_actions_count,
		)

		initial_count = get_pending_actions_count()
		self.assertEqual(initial_count, 1)

		doc_dict = {"doctype": "ToDo", "name": todo.name}
		result = apply_workflow(doc_dict, "Approve")

		self.assertIsNotNone(result)
		self.assertEqual(result.workflow_state, "Approved")

		todo.reload()
		self.assertEqual(todo.workflow_state, "Approved")
		self.assertEqual(todo.status, "Closed")

		after_count = get_pending_actions_count()
		self.assertEqual(after_count, 0)

		user.remove_roles("Test Approver", "System Manager")

	def test_reject_action_changes_state(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		todo = create_new_todo()

		todo.reload()
		self.assertEqual(todo.workflow_state, "Pending")

		from frappe.model.workflow import apply_workflow
		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_actions_count,
		)

		initial_count = get_pending_actions_count()
		self.assertEqual(initial_count, 1)

		doc_dict = {"doctype": "ToDo", "name": todo.name}
		result = apply_workflow(doc_dict, "Reject")

		self.assertIsNotNone(result)
		self.assertEqual(result.workflow_state, "Rejected")

		todo.reload()
		self.assertEqual(todo.workflow_state, "Rejected")

		after_count = get_pending_actions_count()
		self.assertEqual(after_count, 0)

		user.remove_roles("Test Approver", "System Manager")

	def test_pending_approvals_page_api_wrapper(self):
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

	def test_get_document_info_returns_valid_data(self):
		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_document_info,
		)

		todo = create_new_todo()

		doc_info = get_document_info("ToDo", todo.name)
		self.assertIn("title", doc_info)
		self.assertIn("owner", doc_info)
		self.assertEqual(doc_info["owner"], frappe.session.user)

	def test_empty_pending_approvals_returns_empty_list(self):
		user = frappe.get_doc("User", "test2@example.com")
		user.add_roles("Test Approver", "System Manager")
		frappe.set_user("test2@example.com")

		from frappe.workflow.doctype.workflow_action.workflow_action import (
			get_pending_workflow_actions,
			get_pending_actions_count,
		)

		actions = get_pending_workflow_actions()
		self.assertEqual(len(actions), 0)

		count = get_pending_actions_count()
		self.assertEqual(count, 0)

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
