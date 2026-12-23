"""Store evaluation API credentials locally, using a hidden terminal prompt."""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / '.local/evaluation/providers.json'


def load_provider(name):
    providers = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    provider = providers.get(name)
    if not provider:
        raise ValueError('Provider not configured: ' + name)
    key = os.environ.get(provider['key_env']) or provider.get('api_key', '')
    if not key:
        raise ValueError('Credential missing for provider: ' + name)
    return {**provider, 'api_key': key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='openai')
    parser.add_argument('--base-url', default='https://api.openai.com/v1')
    parser.add_argument('--protocol', choices=['responses', 'chat_completions'], default='responses')
    parser.add_argument('--key-env', default='OPENAI_API_KEY')
    parser.add_argument('--status', action='store_true')
    args = parser.parse_args()
    if args.status:
        providers = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
        for name, item in providers.items():
            print(json.dumps({'name': name, 'base_url': item['base_url'],
                              'protocol': item['protocol'],
                              'credential_present': bool(os.environ.get(item['key_env']) or item.get('api_key'))}))
        if not providers:
            print('No evaluation providers configured.')
        return
    parsed = urlsplit(args.base_url)
    if parsed.scheme not in ['http', 'https'] or not parsed.hostname or parsed.username or parsed.password:
        parser.error('Use an API base URL without embedded credentials.')
    if parsed.scheme != 'https' and parsed.hostname not in ['localhost', '127.0.0.1', '::1']:
        parser.error('Remote endpoints require HTTPS.')
    key = os.environ.get(args.key_env)
    if not key:
        if not sys.stdin.isatty():
            parser.error('Run this setup in an interactive terminal, or configure the named environment variable.')
        key = getpass.getpass('API key (hidden; never send it in chat): ').strip()
    if not key:
        parser.error('Empty API key; no configuration written.')
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(CONFIG.parent, 0o700)
    providers = json.loads(CONFIG.read_text()) if CONFIG.exists() else {}
    providers[args.name] = {'base_url': args.base_url.rstrip('/'), 'protocol': args.protocol,
                            'key_env': args.key_env, 'api_key': key}
    # Create the temporary file with restrictive permissions before writing bytes.
    temporary = CONFIG.with_suffix('.tmp')
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.fchmod(fd, 0o600)
    with os.fdopen(fd, 'w') as handle:
        json.dump(providers, handle, indent=2)
        handle.write('\n')
    temporary.replace(CONFIG)
    print('Saved provider ' + args.name + '. Credentials remain in ignored .local/evaluation/.')


if __name__ == '__main__':
    main()
