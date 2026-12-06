"""Patches the freshly generated android/ project: permissions, localhost-only cleartext, signing."""
import pathlib, re, sys
A = pathlib.Path('android/app')
man = A / 'src/main/AndroidManifest.xml'
t = man.read_text()
if 'android.permission.INTERNET' not in t:
    t = t.replace('<application', '<uses-permission android:name="android.permission.INTERNET"/>\n    <application', 1)
t = re.sub(r'android:label="[^"]*"', 'android:label="Cutout Studio"', t, count=1)
if 'networkSecurityConfig' not in t:
    t = t.replace('<application', '<application\n        android:networkSecurityConfig="@xml/network_security_config"\n        android:allowBackup="false"', 1)
man.write_text(t)
xml = A / 'src/main/res/xml'; xml.mkdir(parents=True, exist_ok=True)
(xml / 'network_security_config.xml').write_text('''<?xml version="1.0" encoding="utf-8"?>
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />
    <domain-config cleartextTrafficPermitted="true">
        <domain includeSubdomains="false">127.0.0.1</domain>
        <domain includeSubdomains="false">localhost</domain>
    </domain-config>
</network-security-config>
''')
kts, grv = A / 'build.gradle.kts', A / 'build.gradle'
if kts.exists():
    g = kts.read_text()
    if 'key.properties' not in g:
        g = 'import java.util.Properties\nimport java.io.FileInputStream\n\n' + g
        block = '''android {
    signingConfigs {
        create("release") {
            val props = Properties()
            val f = rootProject.file("key.properties")
            if (f.exists()) props.load(FileInputStream(f))
            keyAlias = props["keyAlias"] as String?
            keyPassword = props["keyPassword"] as String?
            storeFile = (props["storeFile"] as String?)?.let { file(it) }
            storePassword = props["storePassword"] as String?
        }
    }'''
        assert 'android {' in g, 'android block not found'
        g = g.replace('android {', block, 1)
        assert 'signingConfigs.getByName("debug")' in g, 'debug signing line not found'
        g = g.replace('signingConfigs.getByName("debug")', 'signingConfigs.getByName("release")')
    kts.write_text(g)
elif grv.exists():
    g = grv.read_text()
    if 'key.properties' not in g:
        pre = '''def keystoreProperties = new Properties()
def keystorePropertiesFile = rootProject.file('key.properties')
if (keystorePropertiesFile.exists()) { keystoreProperties.load(new FileInputStream(keystorePropertiesFile)) }
'''
        block = '''android {
    signingConfigs {
        release {
            keyAlias keystoreProperties['keyAlias']
            keyPassword keystoreProperties['keyPassword']
            storeFile keystoreProperties['storeFile'] ? file(keystoreProperties['storeFile']) : null
            storePassword keystoreProperties['storePassword']
        }
    }'''
        g = pre + g.replace('android {', block, 1)
        assert 'signingConfigs.debug' in g, 'debug signing line not found'
        g = g.replace('signingConfigs.debug', 'signingConfigs.release')
    grv.write_text(g)
else:
    sys.exit('no build.gradle(.kts) found')
print('android patched')
