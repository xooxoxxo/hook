# Adopt an existing Compose Pond

Use `hook pond adopt` during an approved maintenance window to move an existing single-service Compose Pond to a signed managed release. Keep a verified database snapshot, the old image by immutable ID, the original Compose file and its protected environment together. A rehearsal on copies should pass before scheduling the window.

This procedure verifies the legacy schema 5 to schema 7 transition. The operator must identify the existing project, service folder, named data volume, backup bind mount, exact running image ID and HTTPS origin. Confirm that the Mac already uses that origin, and that the approved owner key and dependent clients are accounted for. The stack folder must be owned by the SSH user and private (0700), with an owned, protected `.env`. These permissions need review on a shared server. Retain the SSH connection for recovery. Allow space for the original volume, candidate, snapshots and recovery verification.

The following Bash example uses illustrative names. Set `old_image` to the verified running image ID. Copy its full `sha256:` value from your inventory. Use an approved exact target version and the server's actual platform.

```bash
target=(operator@pond.example --folder '~/stacks/queue' --url https://pond.example
        --project queue --volume queue_data --source-image "$old_image")
hook pond adopt prepare "${target[@]}" --release 1.17.0 --platform linux/amd64
hook pond adopt inspect "${target[@]}"
hook pond adopt fence "${target[@]}"
```

1. Before `prepare`, stop the old service with `docker compose stop mailbox` from its verified stack directory. Leave its container, volume, image and backup mount available. The tool checks the stopped container, project, mounts and environment against the selected configuration. The public origin and the service's ports, networks, host aliases, restart policy and health check come from this stack.
2. `prepare` verifies and pulls the signed target, snapshots the idle original volume, restores the snapshot into a new named volume, compares both copies and binds the candidate database to its installation ID. Its private journal is in `.pond-adoption`. The output names both the original and candidate volumes.
3. `fence` starts the candidate in maintenance mode. It checks the instance reached by HTTPS, version, database and a reversible test transaction. On an installation configured for Telegram, readiness includes read-only checks against the configured bot API. Confirm the operator inventory and test results before authorizing the opening.
4. To return to the original service **before opening**, run `hook pond adopt abort "${target[@]}"`. The tool restores the original Compose configuration, verifies the source volume against its snapshot when available, starts the old image and checks its authenticated HTTP reads. If preparation was interrupted after the journal appeared, abort and verify recovery first. If there is no adoption journal, preparation has not changed the service or volume. Verify the original stopped container ID, image, mounts and unchanged configuration, then start that exact container by ID and check its health and authenticated reads. To try again, stop the restored service and prepare again. Recovery records and volumes remain available to the operator.
5. After traffic is authorized, run `hook pond adopt open "${target[@]}"`. The tool records the opening decision before starting the candidate with writers enabled. If the command is interrupted, inspect the phase and repeat `open` when it reports `opening`. Once opening has begun, recovery requires reconciliation of subsequent writes and credential changes. Automatic legacy rollback is refused.
6. From the existing Mac profile run `hook pond adopt attach "${target[@]}"`, then `hook pond status --json`. Attach checks the remote folder, mounted volume, image, installation ID, routed HTTPS and credentials before saving the local management receipt. Legacy status reports verification of the shared credential. Adopting the existing Mac key and eventually retiring the shared token are separate operator decisions.

After an interruption during fencing or abort, repeat the same operation. Use `inspect` to read the recorded phase. The operator must exclude other writers throughout the window. Fencing and opening each verify the current original volume and all original candidate rows against the protected snapshot. Keep the recovery materials private until their retention window ends. During the initial transition, the recovery path to the legacy image uses `adopt abort` before opening. Subsequent managed release updates use the usual update and rollback commands.
