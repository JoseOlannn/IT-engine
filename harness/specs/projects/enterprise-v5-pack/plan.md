# Plan — enterprise-v5-pack

## Arquitectura y Módulos
1. Nuevo módulo autocontenido [`scripts/enterprise_pack_v5.py`](scripts/enterprise_pack_v5.py) separado de `extra_pack_v4.py`.
2. Integración en [`scripts/routing_engine.py`](scripts/routing_engine.py), [`scripts/office_data.py`](scripts/office_data.py), [`scripts/harness_cli.py`](scripts/harness_cli.py), [`scripts/install_antigravity.py`](scripts/install_antigravity.py) y [`scripts/build_antigravity_harness.py`](scripts/build_antigravity_harness.py).
3. Ala modular `business-hub` en `assets/office/` manteniendo los **18** archivos `< 220` líneas y `0` emojis.
4. Pruebas deterministas por perfil, enrutamiento, plantillas SDD y geometría anti-solapamiento en [`scripts/test_hooks.py`](scripts/test_hooks.py).
