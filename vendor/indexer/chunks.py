# Copyright (c) 2026 LeonitusVIII. MIT license in LICENSE.
# Vendored build_search_chunks from scripts/build_metadata.py
def build_search_chunks(transcript_data, vision_data, interval_seconds):
    chunks = []
    segments = (transcript_data or {}).get("segments", [])
    frames = (vision_data or {}).get("frames", [])

    if segments:
        for segment in segments:
            start = float(segment.get("start", 0))
            end = float(segment.get("end", start))
            text = (segment.get("text") or "").strip()

            nearby_vision = [
                f.get("description", "").strip()
                for f in frames
                if start <= float(f.get("time", 0)) <= end
            ]
            nearby_vision = [v for v in nearby_vision if v]

            combined_parts = []
            if text:
                combined_parts.append(text)
            if nearby_vision:
                combined_parts.append("Visual: " + " ".join(nearby_vision))

            if not combined_parts:
                continue

            chunks.append({
                "start": start,
                "end": end,
                "text": " ".join(combined_parts),
                "sources": [
                    s for s, present in [
                        ("transcript", bool(text)),
                        ("vision", bool(nearby_vision)),
                    ] if present
                ],
            })
        return chunks

    if frames:
        for frame in frames:
            start = float(frame.get("time", 0))
            description = (frame.get("description") or "").strip()
            if not description:
                continue
            chunks.append({
                "start": start,
                "end": start + interval_seconds,
                "text": f"Visual: {description}",
                "sources": ["vision"],
            })

    return chunks


