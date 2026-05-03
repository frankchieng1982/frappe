frappe.pages["pending-workflow-actions"].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Pending Approvals"),
		single_column: true,
	});

	frappe.breadcrumbs.add("Desk");

	new PendingApprovalsPage(page);
};

class PendingApprovalsPage {
	constructor(page) {
		this.page = page;
		this.wrapper = page.body.addClass("no-border");
		this.make();
	}

	make() {
		this.setup_page_actions();
		this.render_loading_state();
		this.load_pending_actions();
		this.start_count_update();
	}

	setup_page_actions() {
		this.page.add_inner_button(__("Refresh"), () => {
			this.refresh();
		});

		this.page.set_secondary_action(__("View All Workflow Actions"), () => {
			frappe.set_route("List", "Workflow Action");
		});
	}

	start_count_update() {
		this.update_count();
		this.countInterval = setInterval(() => {
			this.update_count();
		}, 30000);
	}

	update_count() {
		frappe.call({
			method: "frappe.workflow.doctype.workflow_action.workflow_action.get_pending_actions_count",
			callback: (r) => {
				if (r.message !== undefined) {
					this.update_badge_count(r.message);
				}
			},
		});
	}

	update_badge_count(count) {
		if (count > 0) {
			$(document).trigger("update_notification_count", {
				"Workflow Action": count,
			});
		}
	}

	render_loading_state() {
		this.wrapper.html(`
			<div class="text-center py-5">
				<div class="spinner-border text-muted" role="status">
					<span class="sr-only">${__("Loading...")}</span>
				</div>
				<p class="mt-3 text-muted">${__("Loading pending approvals...")}</p>
			</div>
		`);
	}

	render_empty_state() {
		this.wrapper.html(`
			<div class="text-center py-5">
				<div class="empty-state">
					<img src="/assets/frappe/images/ui-states/notification-empty-state.svg"
						alt="No pending approvals" class="null-state mb-4" style="max-width: 200px;">
					<div class="title">${__("No Pending Approvals")}</div>
					<div class="subtitle text-muted mt-2">
						${__("You have no documents waiting for your approval.")}
					</div>
				</div>
			</div>
		`);
	}

	load_pending_actions() {
		frappe.call({
			method: "frappe.workflow.doctype.workflow_action.workflow_action.get_pending_workflow_actions",
			args: { limit: 50 },
			callback: (r) => {
				if (r.message && r.message.length > 0) {
					this.render_pending_actions(r.message);
				} else {
					this.render_empty_state();
				}
			},
		});
	}

	render_pending_actions(actions) {
		const grouped = this.group_by_doctype(actions);

		let html = `
			<div class="pending-approvals-container py-4">
				<div class="row mb-4">
					<div class="col-md-12">
						<div class="page-description text-muted mb-4">
							${__("You have {0} document(s) waiting for your approval.").replace("{0}", `<strong>${actions.length}</strong>`)}
						</div>
					</div>
				</div>
		`;

		for (const [doctype, items] of Object.entries(grouped)) {
			html += this.render_doctype_section(doctype, items);
		}

		html += `</div>`;
		this.wrapper.html(html);
		this.bind_events();
	}

	group_by_doctype(actions) {
		const grouped = {};
		actions.forEach((action) => {
			const doctype = action.reference_doctype;
			if (!grouped[doctype]) {
				grouped[doctype] = [];
			}
			grouped[doctype].push(action);
		});
		return grouped;
	}

	render_doctype_section(doctype, items) {
		let html = `
			<div class="doctype-section mb-5">
				<div class="section-header d-flex align-items-center mb-3">
					<h3 class="section-title mb-0 mr-3">${__(doctype)}</h3>
					<span class="badge badge-pill badge-secondary">${items.length}</span>
				</div>
				<div class="items-container">
		`;

		items.forEach((item) => {
			html += this.render_action_card(item);
		});

		html += `
				</div>
			</div>
		`;
		return html;
	}

	render_action_card(item) {
		const doc_title = item.doc_title || item.reference_name;
		const workflow_state = item.workflow_state || __("Pending");
		const actions = item.possible_actions || [];
		const creation_date = item.creation
			? frappe.datetime.prettyDate(item.creation)
			: "";
		const doc_owner = item.doc_owner || __("Unknown");
		const card_id = `card-${item.reference_doctype}-${item.reference_name}`.replace(/[^a-zA-Z0-9-_]/g, "-");

		let actions_html = "";
		if (actions.length > 0) {
			actions_html = actions
				.map(
					(a) =>
						`<button class="btn btn-sm btn-outline-primary mr-2 mb-1 action-btn"
							data-doctype="${item.reference_doctype}"
							data-docname="${item.reference_name}"
							data-action="${a.action}"
							data-next-state="${a.next_state}">
							${__(a.action)}
						</button>`
				)
				.join("");
		}

		return `
			<div class="approval-card card mb-3 shadow-sm"
				id="${card_id}"
				data-doctype="${item.reference_doctype}"
				data-docname="${item.reference_name}">
				<div class="card-body">
					<div class="d-flex justify-content-between align-items-start mb-3">
						<div class="flex-grow-1 mr-3">
							<div class="doc-title font-weight-bold h5 mb-1">
								<a href="#" class="doc-link text-dark"
									data-doctype="${item.reference_doctype}"
									data-docname="${item.reference_name}">
									${doc_title}
								</a>
							</div>
							<div class="doc-meta text-muted small">
								<span class="doc-name">${item.reference_name}</span>
								<span class="mx-2">•</span>
								<span class="doc-owner">${__("Created by")} ${doc_owner}</span>
								<span class="mx-2">•</span>
								<span class="doc-date">${creation_date}</span>
							</div>
						</div>
						<div class="state-indicator">
							<span class="badge badge-pill badge-warning workflow-state">
								${workflow_state}
							</span>
						</div>
					</div>

					<div class="actions-row mt-3 pt-3 border-top">
						<div class="d-flex align-items-center">
							<div class="flex-grow-1">
								${actions_html}
							</div>
							<div class="ml-auto">
								<a href="#" class="btn btn-sm btn-light view-doc-btn"
									data-doctype="${item.reference_doctype}"
									data-docname="${item.reference_name}">
									${frappe.utils.icon("es-line-arrow-up-right", "xs")}
									${__("View Document")}
								</a>
							</div>
						</div>
					</div>
				</div>
			</div>
		`;
	}

	bind_events() {
		const me = this;

		this.wrapper.on("click", ".doc-link, .view-doc-btn", function (e) {
			e.preventDefault();
			const doctype = $(this).data("doctype");
			const docname = $(this).data("docname");
			me.open_document(doctype, docname);
		});

		this.wrapper.on("click", ".action-btn", function (e) {
			e.preventDefault();
			const $btn = $(this);
			const doctype = $btn.data("doctype");
			const docname = $btn.data("docname");
			const action = $btn.data("action");
			const nextState = $btn.data("next-state");
			me.execute_workflow_action($btn, doctype, docname, action, nextState);
		});

		this.wrapper.on("click", ".approval-card", function (e) {
			if ($(e.target).closest("a, button").length) return;
			const doctype = $(this).data("doctype");
			const docname = $(this).data("docname");
			me.open_document(doctype, docname);
		});
	}

	open_document(doctype, docname) {
		frappe.set_route("Form", doctype, docname);
	}

	execute_workflow_action($btn, doctype, docname, action, nextState) {
		const me = this;
		const cardId = `card-${doctype}-${docname}`.replace(/[^a-zA-Z0-9-_]/g, "-");
		const $card = $(`#${cardId}`);

		$btn.prop("disabled", true).addClass("btn-loading");
		frappe.dom.freeze(__("Executing workflow action..."));

		frappe.call({
			method: "frappe.model.workflow.apply_workflow",
			args: {
				doc: {
					doctype: doctype,
					name: docname,
				},
				action: action,
			},
			callback: (r) => {
				if (r.message) {
					frappe.show_alert({
						message: __("{0} action executed successfully", [__(action)]),
						indicator: "green",
					});

					me.show_state_transition_animation($card, action, nextState);

					setTimeout(() => {
						me.refresh();
						me.update_count();
					}, 500);
				}
			},
			error: (err) => {
				$btn.prop("disabled", false).removeClass("btn-loading");
				frappe.dom.unfreeze();
				frappe.msgprint({
					title: __("Error"),
					indicator: "red",
					message: err.message || __("Failed to execute workflow action"),
				});
			},
		});
	}

	show_state_transition_animation($card, action, nextState) {
		const $stateBadge = $card.find(".workflow-state");
		const $actions = $card.find(".actions-row");

		$card.addClass("card-success");
		$stateBadge
			.removeClass("badge-warning")
			.addClass("badge-success")
			.text(nextState || __("Completed"));
		$actions.html(`
			<div class="text-success">
				<span class="fa fa-check-circle"></span>
				${__("{0} action executed", [__(action)])}
			</div>
		`);

		frappe.dom.unfreeze();
	}

	refresh() {
		this.render_loading_state();
		this.load_pending_actions();
	}

	destroy() {
		if (this.countInterval) {
			clearInterval(this.countInterval);
		}
	}
}
