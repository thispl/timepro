frappe.pages["timepro-devices"].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "Timepro Devices",
		single_column: true,
	});

	page.set_primary_action("Refresh", () => page.tp_refresh());
	page.set_secondary_action("Punch Logs", () =>
		frappe.set_route("List", "ADMS Punch Log")
	);

	page.main.html(`
		<div class="tp-wrap" style="padding:10px 0;">
			<div id="tp-devices"></div>
			<h5 class="text-muted" style="margin-top:24px;">Command History</h5>
			<div id="tp-history" class="text-muted small"></div>
		</div>
		<style>
			.tp-card{border:1px solid var(--border-color);border-radius:8px;padding:14px 16px;margin-bottom:14px;background:var(--card-bg)}
			.tp-card h6{margin:0;font-weight:600}
			.tp-badge{display:inline-block;padding:2px 10px;border-radius:10px;font-size:11px;font-weight:600}
			.tp-online{background:#d1fae5;color:#065f46}
			.tp-offline{background:#fee2e2;color:#991b1b}
			.tp-muted{color:var(--text-muted);font-size:12px}
			.tp-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;margin:10px 0}
			.tp-stat b{display:block;font-size:16px}
			.tp-actions .btn{margin-right:6px;margin-bottom:6px}
		</style>
	`);

	function esc(v) {
		return frappe.utils.escape_html(v == null ? "" : String(v));
	}

	function ago(ts) {
		if (!ts) return "never";
		return frappe.datetime.comment_when(ts);
	}

	function render_devices(devices) {
		if (!devices.length) {
			return `<p class="text-muted">No devices registered yet. Point a device at this server and it will appear here.</p>`;
		}
		return devices
			.map((d) => {
				const online =
					d.last_seen &&
					frappe.datetime.get_diff(frappe.datetime.now_datetime(), d.last_seen) <
						1 / 60;
				const badge = online
					? `<span class="tp-badge tp-online">Online</span>`
					: `<span class="tp-badge tp-offline">Offline</span>`;
				return `
				<div class="tp-card">
					<div class="row align-items-center">
						<div class="col-md-6">
							<h6>${esc(d.device_name || d.name)} ${badge}</h6>
							<div class="tp-muted">
								SN ${esc(d.serial_number)} &middot; ${esc(d.device_model || "-")}
								&middot; FW ${esc(d.firmware_version || "-")} &middot; push v${esc(d.push_version || "?")}
							</div>
							<div class="tp-muted">${esc(d.location || "")} ${esc(d.company || "")} ${esc(d.last_known_ip || "")}</div>
						</div>
						<div class="col-md-6">
							<div class="tp-grid">
								<div class="tp-stat"><b>${d.today_punches || 0}</b><span class="tp-muted">Punches today</span></div>
								<div class="tp-stat"><b>${d.total_punches || 0}</b><span class="tp-muted">Total logs</span></div>
								<div class="tp-stat"><b>${d.user_count || "-"}</b><span class="tp-muted">Users</span></div>
								<div class="tp-stat"><b>${d.attlog_count || "-"}</b><span class="tp-muted">Device logs</span></div>
								<div class="tp-stat"><b>${d.queued_commands || 0}</b><span class="tp-muted">Queued cmds</span></div>
								<div class="tp-stat"><b>${d.unmapped_punches || 0}</b><span class="tp-muted">Unmapped</span></div>
							</div>
							<div class="tp-muted">Last seen ${ago(d.last_seen)} &middot; Last punch ${ago(d.last_punch)}</div>
						</div>
					</div>
					<div class="tp-actions" style="margin-top:10px;">
						<button class="btn btn-xs btn-default" data-cmd="sync_time" data-dev="${d.name}">Sync Time</button>
						<button class="btn btn-xs btn-default" data-cmd="get_options" data-dev="${d.name}">Get Info</button>
						<button class="btn btn-xs btn-default" data-cmd="get_users" data-dev="${d.name}">Get Users</button>
						<button class="btn btn-xs btn-default" data-cmd="check" data-dev="${d.name}">Check</button>
						<button class="btn btn-xs btn-default" data-cmd="reboot" data-dev="${d.name}">Reboot</button>
						<button class="btn btn-xs btn-default" data-cmd="custom" data-dev="${d.name}">Custom…</button>
					</div>
				</div>`;
			})
			.join("");
	}

	function render_history(rows) {
		if (!rows.length) return "No commands yet.";
		return `<table class="table table-condensed">
			<thead><tr><th>ID</th><th>Device</th><th>Command</th><th>Status</th><th>Ret</th><th>Sent</th><th>Done</th><th>Response</th></tr></thead>
			<tbody>${rows
				.map(
					(r) => `<tr>
					<td>${esc(r.name)}</td><td>${esc(r.device)}</td>
					<td title="${esc(r.command)}">${esc((r.command || "").slice(0, 40))}</td>
					<td>${esc(r.status)}</td><td>${esc(r.return_code)}</td>
					<td>${esc(r.sent_at || "")}</td><td>${esc(r.executed_at || "")}</td>
					<td title="${esc(r.response)}">${esc((r.response || "").slice(0, 30))}</td>
				</tr>`
				)
				.join("")}
			</tbody></table>`;
	}

	page.tp_refresh = function () {
		frappe.call("timepro.api.devices_overview").then((r) => {
			page.main.find("#tp-devices").html(render_devices(r.message || []));
		});
		frappe.call("timepro.api.command_history").then((r) => {
			page.main.find("#tp-history").html(render_history(r.message || []));
		});
	};

	page.main.on("click", "[data-cmd]", function () {
		const dev = $(this).data("dev");
		const cmd = $(this).data("cmd");
		const dev_pv = $(this).closest(".tp-card").find(".tp-muted").first().text();

		if (cmd === "custom") {
			frappe.prompt(
				{ fieldname: "cmd", fieldtype: "Small Text", label: "iClock command", reqd: 1 },
				(v) =>
					frappe.call("timepro.api.queue_command", { device: dev, command: v.cmd }).then(() =>
						frappe.show_alert({ message: "Queued " + v.cmd.slice(0, 40), indicator: "blue" })
					),
				"Send command to " + dev
			);
			return;
		}

		if (cmd === "reboot" || cmd === "clear_log") {
			frappe.confirm(`Really send ${cmd.toUpperCase()} to ${dev}?`, () => do_queue());
		} else {
			do_queue();
		}

		function do_queue() {
			const args =
				cmd === "sync_time"
					? { method: "timepro.api.sync_time", args: { device: dev } }
					: { method: "timepro.api.queue_preset", args: { device: dev, preset: cmd === "get_users" ? (dev_pv.includes("push v3") ? "get_users_v3" : "get_users_v2") : cmd } };
			frappe.call(args.method, args.args).then(() =>
				frappe.show_alert({ message: `Queued for ${dev} (device polls every ~2s)`, indicator: "blue" })
			);
		}
	});

	page.tp_refresh();
	setInterval(() => page.tp_refresh(), 30000);
};
