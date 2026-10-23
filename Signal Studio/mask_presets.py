"""Public references. Context-specific dimensions are not universal compliance masks."""
NXP="https://www.nxp.com/docs/en/data-sheet/IMX8QM1P3AEC.pdf"
TEK="https://download.tek.com/datasheet/PCIExpress-Rx-Test-Suite-Datasheet-EN-US-61W-73782-7.pdf"
TI="https://www.ti.com/lit/an/spracn9e/spracn9e.pdf"
DDR="https://download.tek.com/document/DDR1.pdf"
ETH="https://www.microchip.com/content/dam/mchp/documents/OTH/ApplicationNotes/ApplicationNotes/AN2686-Ethernet-Compliance-Test-10BASET-100BASETX-1000BASET.pdf"

PRESETS=[
 dict(name="Manual / JSON",ui_ps=None,width_ps=None,height_mv=None,shape="diamond",
      source="",context="Masca definita de utilizator. Completeaza dimensiunile si punctul de test."),
 dict(name="PCIe Gen1 — NXP i.MX8 Rx (referinta)",ui_ps=400,width_ps=160,height_mv=175,
      shape="diamond",source=NXP,context="Exemplu Rx Gen1 din datasheet i.MX8QM1P3AEC, tabel 93. Romb construit din dimensiuni; nu geometrie PCI-SIG certificata."),
 dict(name="PCIe Gen2 — NXP i.MX8 Rx (referinta)",ui_ps=200,width_ps=64,height_mv=100,
      shape="diamond",source=NXP,context="Exemplu Rx Gen2 NXP, tabel 93; context de dispozitiv, nu limita universala Tx/CEM."),
 dict(name="PCIe Gen3 — RX stress System (referinta)",ui_ps=125,width_ps=44,height_mv=47.5,
      shape="diamond",source=TEK,context="Calibrare RX stressed eye Gen3 System, BER 1e-12. Valorile centrale, fara tolerante; nu minima generala a unui Tx."),
 dict(name="PCIe Gen4 — RX stress (referinta)",ui_ps=62.5,width_ps=18.75,height_mv=15,
      shape="diamond",source=TEK,context="Calibrare RX stressed eye Gen4, BER 1e-12; fara extrapolare BER sau egalizare in aceasta aplicatie."),
 dict(name="PCIe Gen5 — RX stress (referinta)",ui_ps=31.25,width_ps=9.375,height_mv=15,
      shape="diamond",source=TEK,context="Calibrare RX stressed eye Gen5, BER 1e-12; nu o masca Tx/CEM universala."),
 dict(name="DDR4-1600 — Rx write-trained (referinta)",ui_ps=625,width_ps=125,height_mv=136,
      shape="rectangle",source=DDR,context="Exemplu DRAM Rx: 136 mV x 125 ps (0.2 UI). Centreaza pe Vref si confirma write training/punctul de test."),
 dict(name="LPDDR4-3200 — read (referinta)",ui_ps=312.5,width_ps=190.625,height_mv=140,
      shape="diamond",source=TI,context="TI SPRACN9, tabel 3-3: read 0.61 UI si 140 mV; marje si conditii dispozitiv necesare."),
 dict(name="LPDDR4-4266 — write (referinta)",ui_ps=1e6/4266,width_ps=(1e6/4266)*0.25,height_mv=120,
      shape="rectangle",source=TI,context="TI SPRACN9, tabel 3-3: write 0.25 UI si 120 mV. Verifica Vref si punctul BGA/pad."),
 dict(name="DDR5 — configurare din datasheet",ui_ps=None,width_ps=None,height_mv=None,
      shape="rectangle",source="https://www.jedec.org/standards-documents",
      context="Fara limita universala. Importa masca part-number/speed-bin/read-write/Vref din documentatia aplicabila."),
 dict(name="Ethernet 100BASE-TX — template manual",ui_ps=8000,width_ps=None,height_mv=None,
      shape="diamond",source=ETH,context="MLT-3, 125 MBd. Template normativ multi-regiune: importa poligoanele documentate; nu folosi automat masca binara PCIe."),
 dict(name="Ethernet 1000BASE-T — TM1/manual",ui_ps=8000,width_ps=None,height_mv=None,
      shape="diamond",source="https://www.tek.com/en/documents/application-note/physical-layer-compliance-testing-1000base-t-ethernet",
      context="PAM5, 125 MBd. Teste TM1 peak/droop/template; nu exista un singur ochi binar. Masca necesita mod si normalizare specifice."),
 dict(name="Ethernet 100/1000BASE-T1 — manual",ui_ps=None,width_ps=None,height_mv=None,
      shape="diamond",source="https://www.tek.com/en/datasheet/tekexpress-automotive-ethernet-signal-separation-and-pam3-analysis",
      context="PAM3. Specifica PHY, baud, separarea semnalelor si masca documentata pentru ochiul ales."),
]
