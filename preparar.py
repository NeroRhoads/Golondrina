#!/usr/bin/env python3
"""Golondrina: convierte el codigo de Syncthing-Fork (researchxxl/syncthing-android) en Golondrina.

Uso: python3 preparar.py <carpeta del codigo>
Si el codigo original cambio y algo no se encuentra, falla diciendo que.
"""
import pathlib
import re
import sys

APP_ID = "gonzalo.golondrina"
NOMBRE = "Golondrina"

raiz = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")


def falla(msg):
    print(f"::error::preparar.py: {msg}")
    sys.exit(1)


def leer(rel):
    ruta = raiz / rel
    if not ruta.exists():
        falla(f"no existe {rel}")
    return ruta, ruta.read_text(encoding="utf-8")


def cambiar(rel, viejo_regex, nuevo, minimo=1, desc=""):
    ruta, t = leer(rel)
    t2, n = re.subn(viejo_regex, nuevo, t)
    if n < minimo:
        falla(f"no encontre {desc or viejo_regex} en {rel}")
    ruta.write_text(t2, encoding="utf-8")
    return n


# 1. ID de la app y un solo APK (sin dividir por arquitectura)
cambiar("app/build.gradle.kts", r'applicationId = "[^"]*"', f'applicationId = "{APP_ID}"', desc="applicationId")
cambiar("app/build.gradle.kts",
        r"isEnable = project\.gradle\.startParameter\.taskNames\.any \{[^}]*\}",
        "isEnable = false", desc="splits isEnable")
print(f"[1] ID = {APP_ID}, un solo APK")

# 2. Motor de Syncthing solo para arm64 (los dos telefonos son arm64;
#    compila 4 veces mas rapido y el APK pesa mucho menos)
cambiar("syncthing/build-syncthing.py", r"\n(def fail\()",
        "\nBUILD_TARGETS = [t for t in BUILD_TARGETS if t['arch'] == 'arm64']  # Golondrina\n\n\\1",
        desc="def fail (para filtrar BUILD_TARGETS)")
print("[2] motor solo arm64")

# 3. Valores de privacidad de fabrica.
#    Se ponen en generateConfig(), justo despues de que Syncthing crea config.xml y en el
#    mismo guardado, antes de que Syncthing arranque por primera vez. Asi quedan dentro
#    del propio archivo y no dependen de una marca aparte (la version anterior usaba la
#    pref "golondrina_valores_listos" en updateIfNeeded y no siempre quedaron puestos).
#    Solo pasa al crear una configuracion nueva: despues se pueden cambiar en Ajustes.
CONFIG = "app/src/main/java/com/nutomic/syncthingandroid/util/ConfigXml.java"
BLOQUE = '''
        // Golondrina: valores de fabrica (solo en casa, sin servidores externos).
        Element golOptions = (Element) mConfig.getDocumentElement()
                .getElementsByTagName("options").item(0);
        if (golOptions == null) {
            throw new OpenConfigException();
        }
        changed = setConfigElement(golOptions, "globalAnnounceEnabled", false) || changed;
        changed = setConfigElement(golOptions, "relaysEnabled", false) || changed;
        changed = setConfigElement(golOptions, "natEnabled", false) || changed;
        changed = setConfigElement(golOptions, "localAnnounceEnabled", true) || changed;
        changed = setConfigElement(golOptions, "crashReportingEnabled", false) || changed;
        changed = setConfigElement(golOptions, "urAccepted", Integer.toString(Options.USAGE_REPORTING_DENIED)) || changed;
        android.content.SharedPreferences golPrefs = PreferenceManager.getDefaultSharedPreferences(mContext);
        if (!golPrefs.contains(Constants.PREF_START_SERVICE_ON_BOOT)) {
            golPrefs.edit().putBoolean(Constants.PREF_START_SERVICE_ON_BOOT, true).apply();
        }
        Log.i(TAG, "Golondrina: valores de fabrica puestos en la configuracion nueva.");
'''
cambiar(CONFIG,
        r'(?s)(public void generateConfig\(\)[^{]*\{.*?parseConfig\(\);\n\s*Boolean changed = false;\n)',
        lambda m: m.group(1) + BLOQUE, desc="inicio de generateConfig (parseConfig + Boolean changed)")
_, t = leer(CONFIG)
if "golondrina_valores_listos" in t:
    falla("ConfigXml.java ya trae el bloque viejo de golondrina_valores_listos")

# Valores por defecto del modelo Options (se usan cuando falta un dato): tambien apagados.
OPC = "app/src/main/java/com/nutomic/syncthingandroid/model/Options.java"
for campo, valor in (("globalAnnounceEnabled", "false"), ("relaysEnabled", "false"),
                     ("natEnabled", "false"), ("crashReportingEnabled", "false")):
    cambiar(OPC, rf"(public boolean {campo} = )true;", rf"\g<1>{valor};", desc=f"{campo} en Options")
cambiar(OPC, r"(public int urAccepted = )0;", r"\g<1>-1;", desc="urAccepted en Options")
print("[3] valores de fabrica en la configuracion nueva: sin descubrimiento global, sin relays, "
      "sin NAT, sin informes; siempre en segundo plano")

# 4. Nombre visible
res = raiz / "app/src/main/res"
n = 0
for f in res.glob("values*/strings.xml"):
    t = f.read_text(encoding="utf-8")
    o = t
    t = t.replace("Syncthing-Fork", NOMBRE)
    t = re.sub(r'(<string name="welcome_title">)[^<]*(</string>)',
               lambda m: m.group(1) + ("Bienvenido a \\n" if f.parent.name.startswith("values-es") else "Welcome to \\n") + NOMBRE + m.group(2)
               if f.parent.name in ("values",) or f.parent.name.startswith("values-es") else m.group(0), t)
    if t != o:
        f.write_text(t, encoding="utf-8")
        n += 1
if n < 2:
    falla("no encontre el nombre Syncthing-Fork en los textos")
print(f"[4] nombre cambiado en {n} archivos")

# 5. Icono: golondrina en vuelo (azul marino, garganta rojiza, vientre crema) sobre cielo claro
FRENTE = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="512" android:viewportHeight="512">
    <group android:pivotX="256" android:pivotY="256" android:scaleX="0.8" android:scaleY="0.8">
        <path android:fillColor="#1B2A4A" android:pathData="M236 222C296 166 368 126 446 104C394 148 334 204 288 256Z"/>
        <path android:fillColor="#1B2A4A" android:pathData="M232 262C188 314 138 364 80 404C126 346 170 290 212 242Z"/>
        <path android:fillColor="#1B2A4A" android:pathData="M312 298L430 372L334 324Z"/>
        <path android:fillColor="#1B2A4A" android:pathData="M316 312L384 436L302 320Z"/>
        <path android:fillColor="#1B2A4A" android:pathData="M174 202L156 210L176 216Z"/>
        <path android:fillColor="#1B2A4A" android:pathData="M172 200C188 172 228 170 252 190L338 286C350 300 344 320 326 322C300 324 268 306 244 286L188 238C170 226 164 212 172 200Z"/>
        <path android:fillColor="#F4EAD8" android:pathData="M206 246C230 270 262 296 302 316C282 320 258 308 236 290L204 260Z"/>
        <path android:fillColor="#C2502E" android:pathData="M174 212C178 230 190 244 208 252C202 236 200 222 204 206C194 202 182 204 174 212Z"/>
        <path android:fillColor="#FFFFFF" android:pathData="M196 196A6 6 0 1 0 196 208A6 6 0 1 0 196 196Z"/>
    </group>
</vector>
"""
FONDO = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="512" android:viewportHeight="512">
    <path android:fillColor="#CDEBF7" android:pathData="M0 0h512v512H0z"/>
</vector>
"""
MONO = r"""<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="512" android:viewportHeight="512">
    <group android:pivotX="256" android:pivotY="256" android:scaleX="0.8" android:scaleY="0.8">
        <path android:fillColor="#FFFFFF" android:pathData="M236 222C296 166 368 126 446 104C394 148 334 204 288 256Z"/>
        <path android:fillColor="#FFFFFF" android:pathData="M232 262C188 314 138 364 80 404C126 346 170 290 212 242Z"/>
        <path android:fillColor="#FFFFFF" android:pathData="M312 298L430 372L334 324Z"/>
        <path android:fillColor="#FFFFFF" android:pathData="M316 312L384 436L302 320Z"/>
        <path android:fillColor="#FFFFFF" android:pathData="M174 202L156 210L176 216Z"/>
        <path android:fillColor="#FFFFFF" android:fillType="evenOdd" android:pathData="M172 200C188 172 228 170 252 190L338 286C350 300 344 320 326 322C300 324 268 306 244 286L188 238C170 226 164 212 172 200Z M196 196A6 6 0 1 0 196 208A6 6 0 1 0 196 196Z"/>
    </group>
</vector>
"""
dr = res / "drawable"
(dr / "golondrina_frente.xml").write_text(FRENTE, encoding="utf-8")
(dr / "golondrina_fondo.xml").write_text(FONDO, encoding="utf-8")
leer("app/src/main/res/drawable/ic_monochrome.xml")
(dr / "ic_monochrome.xml").write_text(MONO, encoding="utf-8")
ruta, _ = leer("app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml")
ruta.write_text('''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/golondrina_fondo"/>
    <foreground android:drawable="@drawable/golondrina_frente"/>
    <monochrome android:drawable="@drawable/ic_monochrome" />
</adaptive-icon>
''', encoding="utf-8")
print("[5] icono de golondrina listo")
print("Listo: codigo preparado para Golondrina")
