"""Print the JPEG structure of one file: python -m aletheia.analyzers.jpeg_struct.dump IMAGE"""

import sys
from pathlib import Path

from .bitstream import APP1, DQT, SOF, estimate_quality, is_jpeg, parse_dqt, parse_sof, read_segments
from .exif import parse_exif


def main(path: str) -> None:
    raw = Path(path).read_bytes()
    if not is_jpeg(raw):
        print("No JPEG bitstream: there is no DQT to read.")
        return
    for segment in read_segments(raw):
        print(f"{segment.offset:>9}  {segment.name:<5} {len(segment.payload)} bytes")
        if segment.marker == DQT:
            for table_id, table in parse_dqt(segment.payload).items():
                print(f"table {table_id}:\n{table}")
                if table_id == 0:  # conventionally luminance; the fit uses the luma table
                    quality, error = estimate_quality(table)
                    print(f"closest libjpeg quality: {quality} (mean error {error:.2f})")
        elif segment.marker in SOF:
            print(parse_sof(segment))
        elif segment.marker == APP1:
            print("EXIF:", parse_exif(segment.payload))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
