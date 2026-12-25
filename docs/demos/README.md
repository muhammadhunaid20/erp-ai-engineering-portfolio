# Reproducible application demonstrations

Store genuine screenshots under versioned subfolders, for example
`docs/demos/odoo20/` and `docs/demos/erpnext16/`.

Each demo must include:
- exact Git commit SHA, ERP version and adapter version;
- clean install/upgrade instructions and environment prerequisites;
- synthetic fixture setup and user/company roles;
- numbered reproduction steps and expected output;
- screenshots captured directly from the running application;
- negative permission test showing denied data stays hidden.

Do not commit fabricated UI, generated screenshots, secrets, session cookies,
or real customer/employee/financial records. A screenshot is evidence only for
the specific version and scenario documented.
