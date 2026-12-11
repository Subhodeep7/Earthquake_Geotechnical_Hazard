"""Verify a review ZIP without extracting or executing its contents."""
import hashlib
import json
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def verify(path):
    with ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names)), 'Duplicate archive entries'
        assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts
                   and '\\' not in n and ':' not in n for n in names), 'Unsafe archive path'
        manifest = json.loads(archive.read('review_manifest.json'))
        assert set(names) == set(manifest['files']) | {'review_manifest.json'}, 'Unexpected/missing files'
        assert archive.testzip() is None, 'ZIP CRC failed'
        for name, expected in manifest['files'].items():
            content = archive.read(name)
            assert len(content) == expected['bytes'], name
            assert hashlib.sha256(content).hexdigest() == expected['sha256'], name
    return {'passed': True, 'files_verified': len(manifest['files']),
            'archive_bytes': Path(path).stat().st_size,
            'archive_sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest()}


if __name__ == '__main__':
    print(json.dumps(verify(sys.argv[1]), indent=2))
