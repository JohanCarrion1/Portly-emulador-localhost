import pathlib
pathlib.Path('src/main/python/resources.py').write_text('assets='+repr({f.name:f.read_bytes() for f in pathlib.Path('web').iterdir()}))
