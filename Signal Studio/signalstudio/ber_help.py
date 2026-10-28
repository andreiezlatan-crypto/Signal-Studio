"""Searchable, plain-language definitions for BER analysis."""
from html import escape
import unicodedata
from PySide6 import QtWidgets as Q
from .localization import tr

TERMS=[
('BER — Bit Error Rate / rata erorilor de bit','Proportia bitilor receptionati gresit. BER=1e-12 inseamna o eroare la 10^12 biti in medie. O valoare extrapolata dintr-un model nu demonstreaza ca au fost masurati 10^12 biti.'),
('Bathtub — curba in cada','Arata probabilitatea erorii in functie de momentul in care receptorul citeste bitul. Marginile sunt in acelasi grafic; centrul este zona in care semnalul poate fi citit mai sigur.'),
('UI — Unit Interval / durata unui bit','Intervalul nominal al unui bit NRZ. La 400 milioane biti pe secunda, UI=2.5 ns=2500 ps. Dintr-un eye exportat se poate estima geometric, dar rata reala a emitatorului ramane referinta.'),
('RJ — Random Jitter / jitter aleator','Variatia aleatoare a momentului fronturilor. In model este descrisa printr-o distributie gaussiana. Valoarea din histograma eye este o estimare efectiva, nu separarea fizica exacta a tuturor surselor de jitter.'),
('RMS — Root Mean Square / medie patratica','Masura a marimii variatiei, nu diferenta intre valoarea maxima si minima. Pentru jitter centrat, RMS este deviatia standard sigma. In acest meniu se exprima in picosecunde.'),
('DJ delta-delta — Deterministic Jitter echivalent','Separarea dintre cele doua pozitii ideale ale fronturilor din modelul Dual-Dirac. Aproximeaza efectele deterministe; nu identifica separat interferenta intre simboluri, distorsiunea de factor de umplere sau jitterul periodic.'),
('Dual-Dirac — model cu doua impulsuri','Un model de jitter cu doua pozitii de front, fiecare largita de zgomot gaussian. RJ controleaza largimea, iar DJ delta-delta controleaza separarea. Este o aproximatie statistica.'),
('Densitatea tranzitiilor','Probabilitatea ca valoarea bitului sa se schimbe la urmatorul UI. Pentru date binare aleatoare echilibrate se presupune 50%; pentru 010101 este 100%. Histograma eye nu determina in mod unic aceasta probabilitate.'),
('PDF — Probability Density Function / densitatea probabilitatii','Graficul care arata cum se distribuie erorile de timp. Inaltimea curbei este densitate, nu BER. Aria de sub intreaga distributie normalizata este 1. Unitatea 1/ps inseamna densitate pe picosecunda.'),
('CDF — Cumulative Distribution Function / probabilitate cumulata','Probabilitatea cumulata pana la o anumita valoare. Integrarea cozilor unei distributii temporale permite construirea modelului bathtub.'),
('TIE — Time Interval Error / eroarea de timp a frontului','Diferenta dintre momentul observat al unui front si momentul ideal de referinta. Necesita timpi de front sau waveform cronologic; ocuparea celulelor unui eye nu este aceeasi informatie.'),
('TJ — Total Jitter / jitter total','Latimea jitterului la tinta BER selectata, potrivit modelului. Spre deosebire de RJ RMS, aceasta latime depinde de cat de rar acceptam o eroare.'),
('Tinta BER','Nivelul de probabilitate la care se evalueaza marja de timp. N=12 inseamna tinta 10^-12. Tinta este o cerinta de analiza, nu un rezultat masurat.'),
('Prag RX — pragul receptorului','Tensiunea peste care receptorul decide 1 si sub care decide 0. Modul automat il estimeaza intre nivelurile logice. RX inseamna receptor.'),
('NRZ — Non Return to Zero','Semnal binar cu doua niveluri, cate unul pentru 0 si 1. Modelul acestui meniu nu valideaza automat semnale PAM3/PAM4 cu mai multe niveluri.'),
('AWGN — Additive White Gaussian Noise','Ipoteza de zgomot gaussian aditiv folosita de modelul vertical. Nu este o descriere completa a jitterului temporal sau a tuturor efectelor unui receptor.'),
('Sigma si factor Q','Sigma este deviatia standard a unei distributii. Q compara separarea nivelurilor cu zgomotul lor: un Q mare sugereaza o separare mai buna numai in conditiile modelului ales.'),
('Population — populatia unei celule eye','Ponderea sau numarul de vizite din celula de timp/tensiune. Nu este numarul de biti independenti. Curba observata din aceste ponderi este limitata de grila si de timpul petrecut de fronturi in banda de tensiune.'),
('Slew-rate — panta frontului','Viteza cu care se schimba tensiunea. Fronturile lente petrec mai mult timp in aceeasi banda de tensiune si pot cantari mai mult intr-o histograma eye.'),
('Benzile portocalii si albastre','Portocaliul reprezinta bugetul DJ al modelului; albastrul reprezinta extensia RJ pana la tinta BER. Nu sunt zone exclusive ale evenimentelor fizice: contributiile se suprapun statistic.'),
('Automat sau manual','Implicit, aplicatia detecteaza parametrii si calculeaza rezultatele fara completarea RJ/DJ. Modul manual este optional pentru parametri cunoscuti. UI dedus din geometrie si densitatea tranzitiilor presupusa sunt marcate explicit.'),
('CDR — Clock and Data Recovery / recuperarea ceasului','Mecanismul receptorului care recupereaza momentele de citire din semnal. Un ceas ideal fix si un receptor cu CDR pot produce valori de jitter diferite. Modulul nu reproduce automat CDR-ul aparatului.'),
('ps, ns si 1/ps — unitati','1 ns este o nanosecunda; 1 ps este o picosecunda. 1 ns=1000 ps. Pe graficul densitatii, 1/ps inseamna probabilitate pe unitatea de timp; nu reprezinta o valoare BER.'),
('log10 si notatia 1e-12','log10(BER)=-12 inseamna BER=10^-12=1e-12. Axa logaritmica permite vizualizarea probabilitatilor foarte mici. O tinta desenata la -12 nu demonstreaza atingerea acelei rate.'),
('Mu si sigma: mediile si zgomotul nivelurilor','Mu0 si Mu1 sunt tensiunile medii ale nivelurilor 0 si 1. Sigma0 si Sigma1 sunt deviatiile standard ale acestor tensiuni. Nu sunt aceeasi marime cu jitterul aleator exprimat in ps.'),
('Probabilitatea bitului 1','Proportia bitilor 1 presupusa de modelul vertical, implicit 50%. Nu este identica densitatii tranzitiilor: un pattern lung cu 50% biti 1 poate avea foarte putine schimbari intre biti.'),
('PCHIP — interpolare cubica ce pastreaza forma','Metoda de estimare a valorilor dintre esantioanele waveform-ului, folosita la determinarea crossing-urilor. Nu reconstruieste informatia care lipseste din masurare si nu este acelasi lucru cu netezirea vizuala.'),
('Proxy — estimare indirecta','O estimare din informatia disponibila, cand marimea cautata nu este masurata direct. Aici curba din ocuparea celulelor eye nu este o numarare a bitilor gresiti.'),
('Cozi si extrapolare','Cozile sunt partile rare ale distributiei. Aplicatia testeaza mai multe ferestre si benzi de tensiune inainte de a continua matematic o coada. Linia intrerupta este model, nu populatie masurata.'),
('R patrat — R² si stabilitatea ajustarii','R² descrie cat de bine urmeaza punctele modelul in fereastra testata. Nu reprezinta procentul de corectitudine al BER. Variatia parametrilor intre ferestre si benzi este un diagnostic de sensibilitate, nu interval de incredere.'),
('Cuantile 1–99% si latime 10–90%','Sunt pozitii la anumite probabilitati cumulate ale distributiei observate. Permit descrierea robusta a formei. Deschiderea intre cuantile nu este identica deschiderii la BER=1e-12.'),
('Moment optim si deschidere la tinta — model','Daca ajustarea cozilor este sustinuta, aplicatia cauta momentul de citire cu eroarea minima a modelului si intervalul care satisface tinta. Sunt predictii conditionate, nu masuratori bit-cu-bit.'),
('Model orientativ si lipsa punctelor din centru','Observatiile se termina cand nu mai exista populatie in export. Modelul orientativ punctat arata o ipoteza calculata, nu date noi. Daca diagnosticul respinge cozile, acest statut ramane respins. Zona sub limita axei este marcata fara a inventa BER=0. Numai date observate ascunde modelul.'),
('Ansys si CSV','Ansys poate avea waveform, pattern transmis, modele de canal/receptor si parametri de zgomot in proiect. Exportul CSV al unui eye poate contine numai celule Population. Acest export nu pastreaza automat toate informatiile folosite de analiza Ansys.')]


class BERHelpDialog(Q.QDialog):
    def __init__(self,parent):
        super().__init__(parent);self.setWindowTitle('Ajutor BER / abrevieri');self.resize(760,650)
        layout=Q.QVBoxLayout(self);self.search=Q.QLineEdit();self.search.setPlaceholderText('Cauta: RJ, RMS, PDF, Ansys, tranzitii...');self.search.setClearButtonEnabled(True);layout.addWidget(self.search)
        self.text=Q.QTextBrowser();layout.addWidget(self.text,1)
        close=Q.QPushButton('Inchide');close.clicked.connect(self.accept);layout.addWidget(close)
        self.search.textChanged.connect(self.filter);self.filter('')

    def filter(self,query):
        def normalized(value):
            return ''.join(c for c in unicodedata.normalize('NFKD',value.casefold()) if not unicodedata.combining(c)).replace('-',' ')
        query=normalized(query).strip();parts=[]
        for title,body in TERMS:
            original=title+' '+body
            title=tr(title);body=tr(body)
            haystack=normalized(title+' '+body+' '+original+(' PDF totala' if original.startswith('PDF') else ''))
            if not query or all(word in haystack for word in query.split()):parts.append('<h3>'+escape(title)+'</h3><p>'+escape(body)+'</p>')
        self.text.setHtml(''.join(parts) or '<p>'+tr('Nicio explicatie gasita.')+'</p>')
