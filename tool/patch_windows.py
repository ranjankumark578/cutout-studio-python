import pathlib, re
m = pathlib.Path('windows/runner/main.cpp'); t = m.read_text()
t = t.replace('L"bg_remover"', 'L"Cutout Studio"'); m.write_text(t)
r = pathlib.Path('windows/runner/Runner.rc'); t = r.read_text()
t = re.sub(r'(VALUE "(?:FileDescription|ProductName)", ")[^"]*(")', r'\1Cutout Studio\2', t); r.write_text(t)
print('windows patched')
