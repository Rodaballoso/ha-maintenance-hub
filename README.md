# Nodara Maintenance Hub

Preventive maintenance tracking for Home Assistant: equipment (boiler, heat pump, air conditioning), IT and network (NAS, router, home automation), and vehicles (motorcycles, cars, bicycles).

> **Status: early development (MVP, not yet tested in a live Home Assistant). The safety module is covered by automated tests against Home Assistant 2026.2.** Assets, time and distance triggers, remaining sensors, overdue flags, the "done" button and services are implemented. Hour-based triggers are not implemented yet.

## Features

- Assets with a category: `equipment`, `it`, `vehicle`.
- Maintenance tasks created from **templates** in YAML, so anyone can contribute a new asset type without touching code.
- Triggers by **time** (every N days or months) and by **distance** (km, for vehicles).
- Per task: a sensor with the remaining days (or km), a sensor for "overdue", and a button to mark it as done.
- Services: `add_asset`, `remove_asset`, `mark_done` and `set_odometer`.
- Each asset is a Home Assistant device, so its entities are grouped under it.
- Entity names follow the Home Assistant language (English or Spanish).

## Safety module (new in 0.5)

Turns the safety sensors you already have (smoke, CO, heat, gas, water leak, door and window contacts, motion, glass break, sirens, panic buttons) into a register with a test log, service life and a guided walk test. It works with any brand: it only reads existing entities.

> **Not a certified system.** Your detectors still alarm on their own. This module logs tests and reminds you; it never arms, disarms or silences anything, and it does not replace maintenance by a licensed company.

**Add devices** in **Settings → Devices & services → Nodara Maintenance Hub → Add safety device**: one by one, or **Add several**, which lists the unregistered sensors with a safety device class and adds them in one go.

**Per device:** Status (`ok`, `due_soon`, `overdue`, `eol_soon`, `expired`, `battery_low`, `unavailable`), Last test, Next test, End of life, a Register test button and a Test event.

**Module-wide:** Compliance (%), Pending, Walk test, Walk test progress, a Maintenance mode switch and a Safety maintenance calendar.

**Tests are recorded** by hand, automatically when a smoke/CO/heat/gas/leak/panic device triggers, or in a walk test. Door and motion sensors only count inside a walk test.

**Defaults:** test every 90 days (change it in the integration options, or per device), warn 14 days before, open a repair issue 7 days after, warn 90 days before end of life.

**Walk test:** start it from the card or with `maintenance_hub.safety_walk_test_start`. Each device passes when its sensor turns on and back to rest. Maintenance mode is on during the session: add this condition to automations that should not fire during tests:

```yaml
conditions:
  - condition: state
    entity_id: switch.nodara_seguridad_maintenance_mode
    state: "off"
```

**Actions:** `safety_register_test`, `safety_walk_test_start`, `safety_walk_test_mark`, `safety_walk_test_stop`, `safety_replace_device`, `safety_snooze`, `safety_get_report`.

**Events:** `maintenance_hub_safety_test_due`, `…_test_overdue`, `…_test_recorded`, `…_end_of_life_soon`, `…_walk_test_started`, `…_walk_test_device`, `…_walk_test_completed`. A blueprint in `blueprints/` sends a phone notification for overdue tests.

### Cards

The cards load automatically, no resources to add. Find them in the card picker as **Nodara · …**:

```yaml
type: custom:nodara-safety-overview-card
walk_test_path: /dashboard-seguridad/walk-test   # optional: shows the Start walk test button
---
type: custom:nodara-safety-walk-test-card
---
type: custom:nodara-safety-device-card
entity: sensor.detector_humo_pasillo_status
```

They follow the light or dark theme. Status colours can be changed from your theme with `--nodara-ok`, `--nodara-warn` and `--nodara-alert`. Fonts (Barlow, SIL OFL) are served by the integration, so nothing is loaded from the internet.

## Usage

Create an asset from a template with the `maintenance_hub.add_asset` service. The asset id is written to the Home Assistant log and appears in the attributes of its entities. Use it with `maintenance_hub.mark_done` and `maintenance_hub.set_odometer`.

Setup is done from the UI: **Settings → Devices & services → Add integration → Maintenance Hub**. Only one instance is allowed.

Then, on the integration page, use **Add asset** to add an asset (type, name and odometer), and **Edit** on an asset to change its name and the interval of each task. Each asset is a device with its sensors, overdue flags and "done" buttons.

## Installation (HACS)

1. In HACS, go to **⋮ → Custom repositories**.
2. Add `https://github.com/Rodaballoso/ha-maintenance-hub` with category **Integration**.
3. Install **Maintenance Hub** and restart Home Assistant.

## Templates

Templates live in `custom_components/maintenance_hub/templates/`. Each file describes one asset type:

```yaml
asset_type: motorcycle
category: vehicle
name: Motorcycle
name_es: Moto
tasks:
  - id: oil_change
    name: Oil change
    name_es: Cambio de aceite
    trigger: { km: 6000, months: 12 }
```

Templates shipped so far: boiler, NAS and motorcycle.

## Contributing

Templates are the easiest contribution: add a YAML file with the tasks and intervals for your device or vehicle. Open an issue or a pull request.

## License

MIT. See [LICENSE](LICENSE).

---

# Nodara Maintenance Hub (español)

Seguimiento de mantenimiento preventivo para Home Assistant: equipamiento (caldera, calentador, aire acondicionado, clima), informática y red (NAS, router, domótica) y vehículos (motos, coches, bicicletas).

> **Estado: desarrollo temprano (MVP, aún sin probar en un Home Assistant real).** Están implementados los activos, los disparadores por tiempo y por distancia, los sensores de restante, el indicador de vencida, el botón de "hecho" y los servicios. Los disparadores por horas todavía no están implementados.

## Funcionalidades

- Activos con categoría: `equipment`, `it`, `vehicle`.
- Tareas de mantenimiento creadas desde **plantillas** en YAML, para que cualquiera pueda aportar un nuevo tipo de activo sin tocar código.
- Disparadores por **tiempo** (cada N días o meses) y por **distancia** (km, para vehículos).
- Por tarea: un sensor con los días (o km) restantes, un sensor de "vencida" y un botón para marcarla como hecha.
- Servicios: `add_asset`, `remove_asset`, `mark_done` y `set_odometer`.
- Cada activo es un dispositivo de Home Assistant, así que sus entidades aparecen agrupadas bajo él.
- Los nombres de las entidades siguen el idioma de Home Assistant (inglés o español).

## Módulo de seguridad (nuevo en 0.5)

Convierte los sensores de seguridad que ya tienes (humo, CO, calor, gas, fugas de agua, contactos de puertas y ventanas, movimiento, rotura de cristal, sirenas y pulsadores de pánico) en un registro con historial de pruebas, vida útil y walk test guiado. Funciona con cualquier marca: solo lee entidades existentes.

> **No es un sistema certificado.** Tus detectores siguen sonando por sí mismos. El módulo registra pruebas y recuerda; nunca arma, desarma ni silencia nada, y no sustituye al mantenimiento por empresa habilitada.

**Alta de equipos** en **Ajustes → Dispositivos y servicios → Nodara Maintenance Hub → Añadir equipo de seguridad**: de uno en uno, o con **Añadir varios**, que lista los sensores con clase de seguridad aún sin registrar y los da de alta de una vez.

**Frecuencia por defecto:** prueba cada 90 días, editable en las opciones de la integración y en cada equipo. Avisa 14 días antes, abre un aviso en Reparaciones a los 7 días de retraso y avisa 90 días antes de la caducidad.

**Walk test:** desde la tarjeta o con `maintenance_hub.safety_walk_test_start`. Cada equipo queda correcto cuando su sensor se activa y vuelve a reposo. Durante la sesión se enciende el modo mantenimiento (`switch.nodara_seguridad_modo_mantenimiento` en una instalación en español): añade la condición de arriba a las automatizaciones que no deban saltar durante las pruebas.

Entidades, acciones, eventos y tarjetas: ver la sección en inglés.

## Uso

Crea un activo a partir de una plantilla con el servicio `maintenance_hub.add_asset`. El id del activo se escribe en el registro de Home Assistant y aparece en los atributos de sus entidades. Con ese id usas `maintenance_hub.mark_done` y `maintenance_hub.set_odometer`.

La integración se añade desde la interfaz: **Ajustes → Dispositivos y servicios → Añadir integración → Maintenance Hub**. Solo se permite una instancia.

Después, en la página de la integración, usa **Añadir activo** para crear un activo (tipo, nombre y odómetro), y **Editar** sobre un activo para cambiar su nombre y el intervalo de cada tarea. Cada activo es un dispositivo con sus sensores, indicadores de vencida y botones de "hecho".

## Instalación (HACS)

1. En HACS, ve a **⋮ → Custom repositories**.
2. Añade `https://github.com/Rodaballoso/ha-maintenance-hub` con categoría **Integration**.
3. Instala **Maintenance Hub** y reinicia Home Assistant.

## Plantillas

Las plantillas están en `custom_components/maintenance_hub/templates/`. Cada fichero describe un tipo de activo (ver el ejemplo de arriba). Plantillas incluidas por ahora: caldera, NAS y moto.

## Contribuir

La forma más fácil de contribuir es añadir una plantilla YAML con las tareas y los intervalos de tu equipo o vehículo. Abre un issue o un pull request.

## Licencia

MIT. Ver [LICENSE](LICENSE).
