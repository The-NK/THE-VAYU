import qrcode from "qrcode-generator";
import { useEffect, useMemo, useState } from "react";
import { vayuApi } from "../api/client";

const MARGIN = 4;

function QrCode({ value }: { value: string }) {
  const { size, path } = useMemo(() => {
    const code = qrcode(0, "M");
    code.addData(value);
    code.make();
    const count = code.getModuleCount();
    let path = "";
    for (let row = 0; row < count; row++)
      for (let col = 0; col < count; col++)
        if (code.isDark(row, col)) path += `M${col + MARGIN} ${row + MARGIN}h1v1h-1z`;
    return { size: count + MARGIN * 2, path };
  }, [value]);
  return (
    <svg
      className="pair-qr"
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label="Pairing QR code for your phone"
      shapeRendering="crispEdges"
    >
      <rect width={size} height={size} fill="#fff" />
      <path d={path} fill="#000" />
    </svg>
  );
}

/** Shows a phone where this engine is. The one-time code is never in the QR code. */
export function PhoneLink({ onNotice }: { onNotice: (text: string) => void }) {
  const [info, setInfo] = useState<{ address: string | null; link: string | null } | null>(null);
  useEffect(() => {
    let live = true;
    vayuApi
      .getPairingLink()
      .then((next) => live && setInfo(next))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);
  if (!info) return null;
  if (!info.link)
    return (
      <p className="vayu-muted">
        Phones can’t reach this engine yet. Restart it with the --lan option to pair one.
      </p>
    );
  const link = info.link;
  return (
    <div className="pair-phone">
      <QrCode value={link} />
      <div>
        <strong>Pair a phone</strong>
        <ol>
          <li>Connect the phone to the same network as this PC.</li>
          <li>Scan the QR code, or paste the copied link into Vayu on the phone.</li>
          <li>Check that the phone shows {info.address}, then enter the one-time code.</li>
        </ol>
        <button
          type="button"
          onClick={() =>
            void navigator.clipboard.writeText(link).then(
              () => onNotice("Pairing link copied."),
              () => onNotice("Couldn’t copy the link."),
            )
          }
        >
          Copy link
        </button>
      </div>
    </div>
  );
}