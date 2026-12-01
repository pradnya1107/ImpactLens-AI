def verifier_agent(state: dict):
    sources = state.get("sources", [])

    verified_sources = []
    notes = []

    for source in sources:
        url = source.get("url")
        content = source.get("content", "").strip()

        if not url or not content:
            notes.append(
                f"Insufficient source information: {url or 'Missing URL'}"
            )
            continue

        verified_sources.append(source)

    if not verified_sources:
        notes.append(
            "No usable evidence was collected. "
            "The report must identify this limitation."
        )

    return {
        "verified_sources": verified_sources,
        "verification_notes": notes,
        "status": "verified",
    }