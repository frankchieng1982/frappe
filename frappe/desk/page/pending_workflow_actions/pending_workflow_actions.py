# Copyright (c) 2024, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

import frappe
from frappe import _


def get_context(context):
	context.no_cache = True
	context.title = _("Pending Approvals")
	return context


@frappe.whitelist()
def get_pending_actions(limit: int = 20):
	"""Get pending workflow actions for current user.

	This is a wrapper around the workflow_action API that adds
	additional context for the pending approvals page.
	"""
	from frappe.workflow.doctype.workflow_action.workflow_action import (
		get_pending_workflow_actions,
	)

	return get_pending_workflow_actions(limit=limit)


@frappe.whitelist()
def get_pending_count():
	"""Get count of pending workflow actions for current user."""
	from frappe.workflow.doctype.workflow_action.workflow_action import (
		get_pending_actions_count,
	)

	return get_pending_actions_count()
