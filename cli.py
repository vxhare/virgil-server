#!/usr/bin/env python3
"""Admin CLI for Virgil Server management."""
import argparse
import httpx
import json
import os
from getpass import getpass


DEFAULT_SERVER = "http://localhost:8000"


class AdminCLI:
    """CLI for server management."""

    def __init__(self, server_url: str, admin_key: str):
        self.server = server_url.rstrip('/')
        self.headers = {"X-Admin-Key": admin_key}

    def request(self, method: str, endpoint: str, data: dict = None):
        """Make authenticated request."""
        url = f"{self.server}{endpoint}"
        try:
            with httpx.Client() as client:
                if method == "GET":
                    r = client.get(url, headers=self.headers)
                elif method == "POST":
                    r = client.post(url, headers=self.headers, json=data)
                elif method == "PUT":
                    r = client.put(url, headers=self.headers, json=data)
                elif method == "DELETE":
                    r = client.delete(url, headers=self.headers)

                return r.json()
        except Exception as e:
            return {"error": str(e)}

    def stats(self):
        """Show server statistics."""
        result = self.request("GET", "/v1/admin/stats")
        if "error" in result:
            print(f"Error: {result['error']}")
            return

        print("\n=== Virgil Server Stats ===\n")
        print(f"Devices:")
        print(f"  Total:        {result['devices']['total']}")
        print(f"  Active today: {result['devices']['active_today']}")
        print(f"  Active week:  {result['devices']['active_week']}")
        print(f"\nErrors:")
        print(f"  Today:        {result['errors']['today']}")
        print(f"  Unresolved:   {result['errors']['unresolved']}")
        print(f"\nTelemetry:")
        print(f"  Events today: {result['telemetry']['events_today']}")

    def devices(self, active_only: bool = False):
        """List registered devices."""
        params = "?active_only=true" if active_only else ""
        result = self.request("GET", f"/v1/admin/devices{params}")
        if "error" in result:
            print(f"Error: {result['error']}")
            return

        print(f"\n=== Registered Devices ({result['count']}) ===\n")
        for d in result['devices']:
            status = "🟢" if d.get('is_active') else "⚪"
            print(f"{status} {d['device_id']} | {d['platform']} | v{d['client_version']} | {d.get('email', 'no email')}")

    def errors(self, unresolved_only: bool = True):
        """List error reports."""
        params = "?unresolved_only=true" if unresolved_only else "?unresolved_only=false"
        result = self.request("GET", f"/v1/admin/errors{params}")
        if "error" in result:
            print(f"Error: {result['error']}")
            return

        print(f"\n=== Error Reports ({result['count']}) ===\n")
        for e in result['errors']:
            status = "✅" if e.get('is_resolved') else "❌"
            print(f"{status} [{e['id']}] {e['error']} | {e['platform']} v{e['client_version']}")

    def resolve_error(self, error_id: int, notes: str = None):
        """Mark error as resolved."""
        result = self.request("POST", f"/v1/admin/errors/{error_id}/resolve", {"notes": notes})
        if result.get("success"):
            print(f"✅ Error {error_id} marked as resolved")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")

    def telemetry(self, days: int = 7):
        """Show telemetry summary."""
        result = self.request("GET", f"/v1/admin/telemetry/summary?days={days}")
        if "error" in result:
            print(f"Error: {result['error']}")
            return

        print(f"\n=== Telemetry (last {days} days) ===\n")
        for event, count in result.get('events', {}).items():
            print(f"  {event}: {count}")

    def set_device_config(self, device_id: str, config: dict):
        """Set device-specific config."""
        result = self.request("PUT", f"/v1/admin/devices/{device_id}/config", {"config_overrides": config})
        if result.get("success"):
            print(f"✅ Config updated for device {device_id[:8]}...")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")


def main():
    parser = argparse.ArgumentParser(description="Virgil Server Admin CLI")
    parser.add_argument("--server", "-s", default=os.environ.get("VIRGIL_SERVER", DEFAULT_SERVER))
    parser.add_argument("--key", "-k", default=os.environ.get("VIRGIL_ADMIN_KEY"))

    subparsers = parser.add_subparsers(dest="command", help="Command")

    # stats
    subparsers.add_parser("stats", help="Show server statistics")

    # devices
    devices_parser = subparsers.add_parser("devices", help="List devices")
    devices_parser.add_argument("--active", "-a", action="store_true", help="Active devices only")

    # errors
    errors_parser = subparsers.add_parser("errors", help="List error reports")
    errors_parser.add_argument("--all", "-a", action="store_true", help="Include resolved errors")

    # resolve
    resolve_parser = subparsers.add_parser("resolve", help="Resolve an error")
    resolve_parser.add_argument("error_id", type=int, help="Error ID to resolve")
    resolve_parser.add_argument("--notes", "-n", help="Resolution notes")

    # telemetry
    telemetry_parser = subparsers.add_parser("telemetry", help="Show telemetry summary")
    telemetry_parser.add_argument("--days", "-d", type=int, default=7, help="Days to include")

    # config
    config_parser = subparsers.add_parser("config", help="Set device config")
    config_parser.add_argument("device_id", help="Device ID")
    config_parser.add_argument("json_config", help="JSON config to set")

    args = parser.parse_args()

    if not args.key:
        args.key = getpass("Admin API key: ")

    cli = AdminCLI(args.server, args.key)

    if args.command == "stats":
        cli.stats()
    elif args.command == "devices":
        cli.devices(active_only=args.active)
    elif args.command == "errors":
        cli.errors(unresolved_only=not args.all)
    elif args.command == "resolve":
        cli.resolve_error(args.error_id, args.notes)
    elif args.command == "telemetry":
        cli.telemetry(days=args.days)
    elif args.command == "config":
        try:
            config = json.loads(args.json_config)
            cli.set_device_config(args.device_id, config)
        except json.JSONDecodeError:
            print("Error: Invalid JSON config")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
