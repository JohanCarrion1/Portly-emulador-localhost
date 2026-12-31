# Portly

<img src="web/icon.png" width="84" alt="Barco de Portly">

Gestor de proyectos locales para Windows x64, Linux x64 y Android 8+ (arm64 y x86_64). Descarga los binarios firmados en [Releases](https://github.com/JohanCarrion1/emulador-local-host/releases). La firma es propia. Windows puede mostrar SmartScreen. Comprueba las sumas y el certificado antes de instalar.

## PC

Abre Portly.exe o extrae el tar y ejecuta ./Portly en Linux. Se abre una interfaz en el navegador local. Mantén abierta la consola y usa Ctrl+C al terminar. Desde código fuente usa Python 3.11+ con `python portly.py`. Para ejecutar proyectos Node instala Node.js con npm. Para clonar instala Git. También puedes copiar carpetas dentro de Portly en tu directorio personal y pulsar **Actualizar proyectos**.

1. En GitHub pega la URL HTTPS de un repositorio. Elige una rama opcional. Descargar extrae una copia sin historial (máximo 100 MB comprimidos, 500 MB extraídos). Clonar conserva el historial.
2. Para acceder a repositorios privados crea un token de acceso detallado con lectura de **Contents** y **Metadata** solo en los repositorios necesarios. Pégalo en GitHub y pulsa Conectar. Selecciona un resultado y luego descarga o clona. Desconectar borra el token de la interfaz. No se guarda en el remoto ni se usa para posteriores operaciones de Git, que dependen de tu configuración local.
3. Inicio → Iniciar ejecuta dev o start e instala dependencias si falta node_modules. Sin esos scripts se sirve index.html. Terminal permite elegir cualquier script npm, instalar, reiniciar, detener y ejecutar comandos no interactivos, uno por proyecto. PORT solo tiene efecto si el programa lo admite. Para Vite puedes usar `npm run dev -- --host 127.0.0.1 --port 5173`. Las acciones de Git requieren detener primero el servidor de ese proyecto.
4. Archivos permite leer y editar texto UTF-8 inferior a 1 MB. Guarda antes de cambiar de pantalla. Los cambios sobrescriben el archivo.

**Seguridad.** Los comandos, dependencias y scripts se ejecutan con tus permisos, sin aislamiento. Inspecciona el código antes de confiar. No compartas la URL de control con su fragmento secreto. La vista estática escucha solo en loopback y sirve archivos del proyecto. Los scripts externos deciden sus propias interfaces de red. Evita proyectos con secretos o páginas maliciosas.

## Android

El APK usa una WebView con motor Python integrado para GitHub, descarga, edición y sitios estáticos. Android puede suspender el servidor en segundo plano. El APK independiente no incluye Git, Node ni una shell. Para usar la edición completa en Android instala Termux desde su distribución oficial y ejecuta en su propio entorno:

```sh
pkg install python git nodejs-lts
git clone https://github.com/JohanCarrion1/emulador-local-host.git
cd emulador-local-host
python portly.py
```

Termux abre la interfaz en el navegador y usa su propia carpeta de proyectos, separada del APK.

## Compilar y actualizar

La compilación normal solo ejecuta pruebas y compila. El flujo manual de compilación genera archivos intermedios para el responsable de firma. Instala únicamente desde Releases o Descargas firmadas. Tras firmar, guarda los seis archivos de distribución en la rama downloads, dentro del directorio de versión. Crea la versión de GitHub con su etiqueta y actualiza VERSION en main para verificar y publicar. Para Android usa el mismo applicationId app.portly, la clave original y un versionCode superior. El flujo toma el número de ejecución. Para Windows cierra Portly y reemplaza el EXE. Actualización manual. Mantén el almacén PKCS12 y la contraseña fuera del repositorio. Usa el script de firma en Linux con Android Build Tools, osslsigncode y OpenSSL. Pasa las rutas absolutas en los argumentos siguientes. El directorio de entrada debe contener Portly, Portly.exe y Portly-release-unsigned.apk, descargados del mismo flujo.

```sh
bash sign.sh /ruta/binarios /ruta/portly.p12 /ruta/password /ruta/salida
openssl dgst -sha256 -verify <(openssl x509 -in portly.crt -noout -pubkey) -signature SHA256SUMS.sig SHA256SUMS
sha256sum -c SHA256SUMS
```

Huella SHA-256 del certificado público de Portly: `55157cdebd30c88bbb407fa4bc2e52a2348a8f6e3cfbd37216c51b353f02b9aa`.
