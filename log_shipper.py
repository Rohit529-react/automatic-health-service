import argparse
import os
import time

from dotenv import load_dotenv

from kreo.shipper import enqueue_log_line, tail_file

load_dotenv()


def main():
    parser = argparse.ArgumentParser(description="Ship local log files into the Redis queue.")
    parser.add_argument("path", help="Path to the log file to tail.")
    parser.add_argument("--delay", type=float, default=1.0, help="Seconds between file checks.")
    parser.add_argument("--source", default="file", help="Source label for the shipped log lines.")
    args = parser.parse_args()

    if not os.path.exists(args.path):
        raise FileNotFoundError(args.path)

    print(f"[shipper] tailing {args.path} and sending lines to queue")
    try:
        tail_file(args.path, source=args.source, delay=args.delay)
    except KeyboardInterrupt:
        print("[shipper] stopped by user")


if __name__ == "__main__":
    main()
