"""Fetch a pinned upstream checkout locally; never vendor it into this repository."""
import argparse, hashlib, pathlib, tarfile, urllib.request, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
COMMIT = '08504213356cbfe9a82bcd33a43cd282945a45df'
SHA256 = '162afc4b4b7f5378dd875fbf8917f2e6bcb7199e2624fd9c1e8822efc3f32181'
p = argparse.ArgumentParser(); p.add_argument('--archive', type=pathlib.Path); a = p.parse_args()
dest = ROOT / '.local/autobio'; dest.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    archive = a.archive or pathlib.Path(tmp) / 'source.tar.gz'
    if not a.archive:
        url = f'https://codeload.github.com/autobio-bench/AutoBio/tar.gz/{COMMIT}'
        print('Downloading pinned AutoBio source...', flush=True)
        with urllib.request.urlopen(url, timeout=60) as response, archive.open('wb') as out:
            while chunk := response.read(1024 * 1024): out.write(chunk)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise SystemExit('Source archive hash mismatch; nothing extracted.')
    with tarfile.open(archive) as tar:
        for member in tar.getmembers():
            rel = pathlib.PurePosixPath(*pathlib.PurePosixPath(member.name).parts[1:])
            if not rel.parts or rel.parts[0] not in ('autobio', 'README.md'): continue
            if member.issym() or member.islnk() or member.isdev() or '..' in rel.parts:
                raise SystemExit('Unexpected archive entry')
            member.name = str(rel); tar.extract(member, dest)
print(f'AutoBio ready: {dest / "autobio"}')
