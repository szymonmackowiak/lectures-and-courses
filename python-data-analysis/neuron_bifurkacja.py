"""
Rekurencyjny neuron  x_{n+1} = (w*x_n + b)^2  -- badanie układu i diagram bifurkacyjny.

Dla w = 1 podstawienie z_n = x_n + b daje z_{n+1} = z_n^2 + b, czyli rzeczywistą
rodzinę kwadratową (oś rzeczywista zbioru Mandelbrota, c = b). Orbita jest ograniczona
dla b ∈ [-2, 0.25]; bifurkacje podwojenia okresu wypadają przy
b ≈ -0.75, -1.25, -1.3681, -1.3940, -1.4012, ... -> punkt akumulacji b_inf ≈ -1.40116.
"""
import numpy as np
import matplotlib.pyplot as plt


class RekurencyjnyNeuron:
    """Działa zarówno dla skalarów, jak i dla tablic numpy (wiele neuronów naraz)."""

    def __init__(self, x0, w, b):
        self.w = w
        self.b = b
        self.xn = x0

    def odp(self):
        xnp1 = (self.w * self.xn + self.b) ** 2
        self.xn = xnp1
        return xnp1

    def pochodna(self):
        """f'(x) = 2w(wx + b) -- potrzebne do wykładnika Lapunowa."""
        return 2 * self.w * (self.w * self.xn + self.b)


def badaj_uklad(b_tab, x0=0.25, w=1.0, n_przejsciowe=1000, n_zapis=200, prog=1e6):
    """
    Dla każdej wartości b iteruje neuron, odrzuca n_przejsciowe kroków,
    zapisuje n_zapis kolejnych stanów (atraktor) i liczy wykładnik Lapunowa.
    Orbity uciekające do nieskończoności oznaczane są jako NaN.
    """
    b_tab = np.asarray(b_tab, dtype=float)
    neuron = RekurencyjnyNeuron(np.full_like(b_tab, x0), w, b_tab)
    uciekl = np.zeros(b_tab.shape, dtype=bool)

    with np.errstate(over="ignore", invalid="ignore"):
        for _ in range(n_przejsciowe):
            neuron.odp()
            uciekl |= ~np.isfinite(neuron.xn) | (np.abs(neuron.xn) > prog)
            neuron.xn = np.where(uciekl, 0.0, neuron.xn)  # zatrzymaj uciekające

        atraktor = np.empty((n_zapis, b_tab.size))
        suma_log = np.zeros(b_tab.size)
        for k in range(n_zapis):
            suma_log += np.log(np.abs(neuron.pochodna()) + 1e-300)
            atraktor[k] = neuron.odp()
            uciekl |= ~np.isfinite(neuron.xn) | (np.abs(neuron.xn) > prog)
            neuron.xn = np.where(uciekl, 0.0, neuron.xn)

    lapunow = suma_log / n_zapis
    atraktor[:, uciekl] = np.nan
    lapunow[uciekl] = np.nan
    return atraktor, lapunow


def okres_orbity(orbita, tol=1e-6, max_okres=64):
    """Najmniejszy okres orbity (po stanie przejściowym) lub None, jeśli brak (chaos)."""
    for p in range(1, max_okres + 1):
        if np.all(np.abs(orbita[p:] - orbita[:-p]) < tol):
            return p
    return None


if __name__ == "__main__":
    # --- 1. Pojedyncza symulacja (jak w oryginalnym kodzie) ---------------------
    x0, w, b = 0.25, 1.0, -0.2
    neuron = RekurencyjnyNeuron(x0, w, b)
    wyniki = [neuron.odp() for _ in range(100)]
    print(f"b = {b}: x_100 = {wyniki[-1]:.6f}")

    # --- 2. Okresy w punktach charakterystycznych ------------------------------
    b_punkty = [-0.2, -0.75, -1.0, -1.25, -1.3, -1.3681, -1.38, -1.3940, -1.4012, -1.5, -1.75]
    print("\n   b        okres   λ (Lapunow)")
    atr_p, lap_p = badaj_uklad(b_punkty, x0, w, n_przejsciowe=20000, n_zapis=512)
    for j, bj in enumerate(b_punkty):
        p = okres_orbity(atr_p[:, j])
        print(f"{bj:9.4f}   {str(p) if p else 'chaos/?':>7}   {lap_p[j]: .4f}")
    # Uwaga: dokładnie w punkcie bifurkacji zbieżność jest bardzo wolna (λ ≈ 0).

    # --- 3. Stała Feigenbauma z podanych punktów bifurkacji --------------------
    b_bif = np.array([-0.75, -1.25, -1.3681, -1.3940, -1.4012])
    d = np.diff(b_bif)
    print("\nPrzybliżenia stałej Feigenbauma δ = Δb_k / Δb_{k+1}:")
    for k in range(len(d) - 1):
        print(f"  δ_{k + 1} = {d[k] / d[k + 1]:.4f}")
    print("  (wartość graniczna δ ≈ 4.6692)")

    # --- 4. Diagram bifurkacyjny ----------------------------------------------
    b_skan = np.linspace(-2.0, 0.25, 4000)
    atraktor, lapunow = badaj_uklad(b_skan, x0, w)

    # zapis wyników do dalszej obróbki (np. gnuplot, Origin, Excel)
    B = np.broadcast_to(b_skan, atraktor.shape)
    dane = np.column_stack([B.ravel(), atraktor.ravel()])
    dane = dane[np.isfinite(dane[:, 1])]
    np.savetxt("bifurkacja.csv", dane, delimiter=",", header="b,x", comments="", fmt="%.8f")
    np.savetxt("lapunow.csv", np.column_stack([b_skan, lapunow]),
               delimiter=",", header="b,lambda", comments="", fmt="%.8f")
    np.savez("wyniki_bifurkacja.npz", b=b_skan, atraktor=atraktor, lapunow=lapunow)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1.4]})
    ax1.plot(B.ravel(), atraktor.ravel(), ",", color="#1f3a5f", alpha=0.35)
    for bb in b_bif:
        ax1.axvline(bb, color="#b0b0b0", lw=0.8, ls="--", zorder=0)
        ax2.axvline(bb, color="#b0b0b0", lw=0.8, ls="--", zorder=0)
    ax1.set_ylabel("x (stany atraktora)")
    ax1.set_title(r"Diagram bifurkacyjny neuronu $x_{n+1}=(w\,x_n+b)^2$, $w=1$, $x_0=0.25$")

    ax2.plot(b_skan, lapunow, color="#1f3a5f", lw=0.8)
    ax2.axhline(0, color="#555555", lw=0.8)
    ax2.set_ylim(-3, 1)
    ax2.set_ylabel("λ (Lapunow)")
    ax2.set_xlabel("b (bias)")
    ax2.text(-0.9, 0.5, "λ > 0: chaos,  λ < 0: orbita okresowa", fontsize=9, color="#555555")
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.2, lw=0.5)
    fig.tight_layout()
    fig.savefig("diagram_bifurkacyjny.png", dpi=200)

    # Powiększenie kaskady podwojeń okresu
    b_zoom = np.linspace(-1.45, -0.7, 4000)
    atr_z, _ = badaj_uklad(b_zoom, x0, w, n_przejsciowe=3000, n_zapis=300)
    fig2, ax = plt.subplots(figsize=(10, 5))
    ax.plot(np.broadcast_to(b_zoom, atr_z.shape).ravel(), atr_z.ravel(), ",",
            color="#1f3a5f", alpha=0.35)
    for bb in b_bif:
        ax.axvline(bb, color="#b0b0b0", lw=0.8, ls="--", zorder=0)
    ax.set_xlabel("b (bias)")
    ax.set_ylabel("x")
    ax.set_title("Kaskada podwojeń okresu (przerywane linie: b1…b5)")
    ax.spines[["top", "right"]].set_visible(False)
    fig2.tight_layout()
    fig2.savefig("diagram_bifurkacyjny_zoom.png", dpi=200)
    plt.show()
