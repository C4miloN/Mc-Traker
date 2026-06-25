# ⛏ Mc-Tracker

Aplicación que detecta automáticamente cuando abres y cierras **Minecraft Java Edition** y registra el tiempo jugado.

## Características

- **Detección automática** — detecta cuando Minecraft (`javaw.exe`) se abre y se cierra cada 60 segundos
- **Registro en JSON** — guarda toda la información en `sessions.json` (fecha, inicio, fin, duración)
- **Tiempo total acumulado** — suma automática de todas las sesiones
- **Interfaz oscura** — hecha con tkinter, tema oscuro
- **Bandeja del sistema** — al minimizar se oculta en la bandeja
- **Inicio con Windows** — opción para que arranque automáticamente al encender el PC
- **Exportable a .exe** — se puede compilar en un solo ejecutable portable

## Requisitos

- Python 3.8 o superior
- Dependencias: `pip install -r requirements.txt`

## Uso

```bash
python main.py
```

### Compilar a .exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "Mc-Tracker" --add-data "sessions.json;." main.py
```

El `.exe` se generará en la carpeta `dist/`.

## Estructura del JSON

```json
{
  "sesiones": [
    {
      "fecha": "2026-06-24",
      "inicio": "14:30:00",
      "fin": "16:45:00",
      "duracion_minutos": 135
    }
  ],
  "total_minutos": 135
}
```

## Controles

| Botón | Acción |
|-------|--------|
| 🔄 Actualizar | Recarga los datos desde el JSON |
| 📋 Registro | Abre el archivo `sessions.json` |
| ☐ Iniciar con Windows | Agrega/quita la entrada de auto-arranque |
| Minimizar (—) | Oculta la ventana a la bandeja del sistema |
| Cerrar (X) | Cierra la aplicación completamente |
