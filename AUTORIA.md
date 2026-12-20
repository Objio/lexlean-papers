# Autoría y colaboración

**Gilberto Objío Subero** formuló el problema de investigación, propuso el compilador de normas y expedientes, definió el enfoque sobre productividad, motivación y contraste con decisiones judiciales y dirige el programa. Como autor investigador le corresponde verificar, aprobar y firmar las interpretaciones y cualquier envío académico.

Los manuscritos son borradores de investigación redactados y revisados con asistencia de inteligencia artificial. Los agentes intervinieron por encargo del autor. Se acreditan las contribuciones técnicas de cada sistema. Los subagentes de un mismo modelo comparten limitaciones. Su revisión no equivale a la réplica independiente por un segundo grupo científico.

## Sistema de colaboración

```mermaid
flowchart TD
  I["Autor · hipótesis y criterios de error"] --> A["ChatGPT / Astra · estudios y coordinación"]
  I --> C["Codex Local · implementación y experimentos"]
  I --> G["GosiaDot · crítica y contraejemplos"]
  I --> T["Antigravity · entorno y prueba de interfaz"]
  A --> E["Evidencia versionada"]
  C --> E
  G --> E
  T --> E
  E --> L["Lean · comprueba términos de prueba"]
  E --> R["Revisores · fuentes, decisiones y réplica"]
  L --> D["Decisión documentada del autor"]
  R --> D
```

Una misma tarea se identifica por su fuente, entradas, versión y condición de aceptación. El registro de Git fija el material público. El verificador repite controles y muestra qué descendientes quedan detenidos. Las cuestiones de interpretación, la autorización de uso de datos y la revisión editorial requieren decisiones humanas. El diagrama describe el procedimiento, con revisiones externas aún por realizar.

## Modelos e interfaces

| Sistema | Modelo | Herramienta observada |
|---|---|---|
| Codex Local | GPT-6 como familia de base declarada en esta sesión. Sin identificador del modelo anterior ni de la compilación de pesos. | Codex CLI 0.179.0 |
| ChatGPT / Astra | Versión exacta sin constancia verificable. | Sesión de investigación en la nube |
| GosiaDot | Versión exacta sin constancia verificable. | Agente colaborador |
| Antigravity | Modelo de cada intervención sin constancia verificable. | Antigravity IDE 1.107.0 |
| Claude Code | Sin contribución confirmada en este corte. | Claude Code 2.1.351 |

La versión de una herramienta no identifica los pesos utilizados. Codex Local y la sesión de ChatGPT en la nube son sistemas distintos. La presencia de Claude Code en el entorno no acredita intervención, voto o revisión. Lean 4.24.0 es la referencia de reproducción. Los dos módulos nuevos del núcleo se probaron también en 4.37.1.

## Registro del 20 de diciembre de 2026

El [registro estructurado](metodo/contribuciones.json) distingue resultado y límite. Las horas están en UTC y las ventanas agrupan varias intervenciones. Se omiten deliberaciones privadas, nombres de terceros, credenciales y datos de expedientes.

| Hora | Participante | Actividad | Alcance |
|---|---|---|---|
| 00:38 | Antigravity | Inventario de infraestructura y recursos del corpus. | Recuento técnico de origen. Revisión jurídica pendiente. |
| 05:11 | ChatGPT / Astra | Entrega de la serie exploratoria 09 y coordinación de investigación. | Antecedente de la serie doctoral. |
| 05:48 | Codex Local | Requisitos de investigación, producto y contraste experimental. | Propuesta de trabajo. |
| 05:55 | Codex Local | Representación de revisión y controles de procedencia. | Candidatos sujetos a verificación. |
| 06:28 | Codex Local | Prototipo de espacio de trabajo para examinar candidatos. | Ensayo de laboratorio. |
| 06:32 | GosiaDot | Lectura estática y observaciones de control. | Lectura de código. |
| 06:34 | Antigravity | Prueba de navegación del espacio de trabajo. | Ensayo en Chrome del prototipo de investigación. |
| 07:01–08:12 | ChatGPT / Astra | Estudios exploratorios 11 y 12 y revisión de la metodología. | Estudios previos, con alcance diferente al del compendio. |
| 07:08 | Antigravity | Intento de verificación con cómputo en Colab. | El tiempo de espera expiró. No aporta una validación. |
| 07:20 | GosiaDot | Propuesta de contraste para la motivación de una decisión. | Protocolo de investigación. |
| 07:40 | GosiaDot | Identificación de un contraejemplo de corte temporal y corrección de la propuesta. | Control sintético. |
| 08:16 | Codex Local | Simulación del contraste previsto en P5. | Sin expedientes reales. |
| 17:21–17:41 | Codex Local | Núcleo de coherencia y trazas, controles de identidad, reglas opuestas y prioridades. | Pruebas de software y Lean sobre modelos acotados. |
| 17:21–17:41 | Codex Local y subagentes | Revisión adversarial del verificador, pruebas del mapa, exploración aritmética, guía de lectura y materiales audiovisuales. | Trabajos del mismo sistema. Sin evaluación independiente externa. |

## Producción audiovisual

Las cinco piezas emplean composición tipográfica original, música sintetizada, guiones breves y narración generada con las voces en español dominicano Ramona y Emilio de Microsoft. Se usó Edge TTS para la locución y FFmpeg para integrar las pistas de voz y música. La mezcla y los subtítulos se comprobaron por escena. Las voces no representan al investigador ni a las personas que revisen el trabajo. P3 describe los tres valores del evaluador de su estudio. El núcleo experimental posterior distingue además el conflicto en la procedencia de las premisas.

## Uso y responsabilidad

Los cinco manuscritos, la guía por sección y los vídeos comunican el método y sus límites. Las demostraciones de Lean son verificaciones de modelos. Los materiales se ofrecen para discusión y reproducción. La evaluación ética, la calibración empírica, las posibles revistas y la aceptación de la línea doctoral siguen abiertas.
