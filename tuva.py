"""Hjälpfunktioner för energianalys och snabba idétester i tranatrana."""


def hälsa(namn: str = "Tuva") -> str:
    """Returnerar en enkel hälsning till en teammedlem."""
    return f"Hej {namn}! Redo för Norrsken Fixathon (Energy & Sustainable Industry)."


def beräkna_dygnskostnad_kr(förbrukning_kwh: list[float], pris_ore_per_kwh: list[float]) -> float:
    """Beräknar total elkostnad i kronor utifrån timvis förbrukning (kWh) och pris (öre/kWh)."""
    if len(förbrukning_kwh) != len(pris_ore_per_kwh):
        raise ValueError("Listorna för förbrukning och pris måste ha lika många värden.")

    total_ore = sum(kwh * pris for kwh, pris in zip(förbrukning_kwh, pris_ore_per_kwh))
    return round(total_ore / 100, 2)


def hitta_topptimmar(priser_ore_per_kwh: list[float], tröskel_ore: float = 120.0) -> list[int]:
    """Returnerar timindex (0–23) där elpriset ligger över angiven tröskel."""
    return [timme for timme, pris in enumerate(priser_ore_per_kwh) if pris > tröskel_ore]


if __name__ == "__main__":
    print(hälsa())

    exempel_förbrukning = [12.0, 11.5, 11.0, 14.0, 22.0, 25.0]
    exempel_priser = [65.0, 58.0, 52.0, 85.0, 145.0, 160.0]

    kostnad = beräkna_dygnskostnad_kr(exempel_förbrukning, exempel_priser)
    topptimmar = hitta_topptimmar(exempel_priser, tröskel_ore=120.0)

    print(f"Kostnad för valda timmar: {kostnad} kr")
    print(f"Timmar med högt pris (> 120 öre/kWh): {topptimmar}")
