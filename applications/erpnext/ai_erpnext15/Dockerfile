ARG ERPNEXT_BASE=frappe/erpnext:version-15
FROM ${ERPNEXT_BASE}
USER frappe
COPY --chown=frappe:0 . /home/frappe/frappe-bench/apps/ai_erpnext15
RUN cd /home/frappe/frappe-bench && ./env/bin/pip install -e apps/ai_erpnext15
