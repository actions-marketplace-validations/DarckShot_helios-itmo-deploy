# Helios ITMO Deploy by DarckShot

A composite GitHub Action that uploads a directory of static files to an ITMO Helios account using SSH and rsync.

## Example

Run this after building a site or downloading its build artifact. The remote parent directory must exist and the deploy account must have write access.

```yaml
- name: Publish static site
  id: deploy
  uses: DarckShot/helios-itmo-deploy@v1
  with:
    host: helios.cs.ifmo.ru
    port: '2222'
    user: ${{ vars.HELIOS_USER }}
    source: site
    destination: public_html/my-site
    key: ${{ secrets.HELIOS_KEY }}
    known-hosts: ${{ secrets.HELIOS_KNOWN_HOSTS }}
    delete: 'false'

- name: Show deployment destination
  env:
    TARGET: ${{ steps.deploy.outputs.destination }}
  run: printf '%s\n' "$TARGET"
```

[Live workflow using the action](https://github.com/DarckShot/webpython-lab1/blob/main/.github/workflows/publish.yml) · [Published site](https://se.ifmo.ru/~s507315/webpython-lab1/).

## Inputs and output

| Input | Required | Meaning |
| --- | --- | --- |
| `host` | No | SSH hostname or IPv4 address. Defaults to `helios.cs.ifmo.ru`. |
| `port` | No | SSH port. Defaults to `2222`. |
| `user` | Yes | SSH login. |
| `source` | Yes | Local directory. rsync transfers its contents and skips symlinks. Relative paths resolve from the workspace. |
| `destination` | Yes | Dedicated remote directory with at least two slash-separated components, for example `public_html/my-site`. Use letters, digits, underscores, hyphens and internal dots. Begin each component with a letter, digit or underscore. |
| `key` | Yes | Unencrypted SSH private key, passed as a repository or environment secret. |
| `known-hosts` | Yes | Trusted server key entries in OpenSSH format. For a non-default port the host field is `[hostname]:port`. Verify the fingerprint with the server administrator before saving the entry. |
| `delete` | No | `false` preserves remote-only files. `true` uses rsync's deferred deletion and removes remote-only files. Use it only for a directory managed entirely by this action. |

The `destination` output contains `user@host:path/` after a successful transfer.

## Compatibility and releases

Tested with GitHub-hosted `ubuntu-24.04` and Helios. Self-hosted Linux runners require Bash, OpenSSH, and rsync with `--delay-updates` and `--delete-delay` support. The remote host must also provide rsync. Keep a stable release reference such as `v1.0.0` or its commit SHA for reproducibility. The `v1` tag follows compatible releases.

[MIT license](LICENSE).
