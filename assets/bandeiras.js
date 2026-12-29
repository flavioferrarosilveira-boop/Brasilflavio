"use strict";
/* Bandeiras: liga o nome escrito na tela (país, estado ou moeda) à imagem. Só enfeita; não muda texto nem número. */
const BANDEIRA = {};
`uf/ac:Acre
uf/al:Alagoas
uf/ap:Amapá
uf/am:Amazonas
uf/ba:Bahia
uf/ce:Ceará
uf/df:Distrito Federal
uf/es:Espírito Santo
uf/go:Goiás
uf/ma:Maranhão
uf/mt:Mato Grosso
uf/ms:Mato Grosso do Sul
uf/mg:Minas Gerais
uf/pr:Paraná
uf/pb:Paraíba
uf/pa:Pará
uf/pe:Pernambuco
uf/pi:Piauí
uf/rn:Rio Grande do Norte
uf/rs:Rio Grande do Sul
uf/rj:Rio de Janeiro
uf/ro:Rondônia
uf/rr:Roraima
uf/sc:Santa Catarina
uf/se:Sergipe
uf/sp:São Paulo
uf/to:Tocantins
af:Afeganistão
al:Albânia
de:Alemanha
ad:Andorra
ao:Angola
ag:Antígua e Barbuda
ar:Argentina|Peso argentino
dz:Argélia
am:Armênia
aw:Aruba
sa:Arábia Saudita|Rial saudita
au:Austrália|Dólar australiano
az:Azerbaijão
bs:Bahamas
bd:Bangladesh
bb:Barbados
bh:Barein
by:Belarus|Bielorússia
bz:Belize
bj:Benim|Benin
bo:Bolívia
bw:Botsuana
br:Brasil|Real brasileiro
bn:Brunei
bg:Bulgária
bf:Burkina Faso
bi:Burundi
bt:Butão
be:Bélgica
ba:Bósnia-Herzegovina
cv:Cabo Verde
cm:Camarões
kh:Camboja
ca:Canadá|Dólar canadense
kz:Casaquistão|Cazaquistão
qa:Catar
td:Chade
cl:Chile|Peso chileno
cn:China|Yuan chinês
hk:China, Hong Kong|Hong Kong
mo:China, Macao|Macau
cy:Chipre
sg:Cingapura|Singapura
co:Colômbia|Peso colombiano
km:Comores
cg:Congo
kp:Coreia do Norte
kr:Coreia do Sul|República da Coreia|Won sul-coreano
cr:Costa Rica
ci:Costa do Marfim
hr:Croácia
cu:Cuba
cw:Curaçao
dk:Dinamarca
dj:Djibouti
dm:Dominica
eg:Egito|Libra egípcia
sv:El Salvador
ae:Emirados Árabes Unidos|Dirham dos Emirados
ec:Equador
er:Eritréia
sk:Eslováquia
si:Eslovênia
es:Espanha
us:Estados Unidos|Dólar dos EUA|Dólar
ee:Estônia
et:Etiópia|Birr etíope
fj:Fiji
ph:Filipinas
fi:Finlândia
fr:França
ga:Gabão
gh:Gana
ge:Geórgia
gd:Granada
gr:Grécia
gt:Guatemala
gy:Guiana
gf:Guiana Francesa
gn:Guiné
gq:Guiné Equatorial
gw:Guiné-Bissau
gm:Gâmbia
ht:Haiti
nl:Holanda|Países Baixos|Países Baixos (Holanda)
hn:Honduras
hu:Hungria
mh:Ilhas Marshall
sb:Ilhas Salomão
id:Indonésia|Rupia indonésia
iq:Iraque
ie:Irlanda
ir:Irã|Rial iraniano
is:Islândia
il:Israel
it:Itália
ye:Iêmen
jm:Jamaica
jp:Japão|Iene japonês
jo:Jordânia
ki:Kiribati
kw:Kuwait
la:Laos
ls:Lesoto
lv:Letônia
lr:Libéria
li:Liechtenstein
lt:Lituânia
lu:Luxemburgo
lb:Líbano
ly:Líbia
mk:Macedônia
mg:Madagascar
mw:Malauí
mv:Maldivas
ml:Mali
mt:Malta
my:Malásia
ma:Marrocos
mq:Martinica
mr:Mauritânia
mu:Maurício
mm:Mianma
fm:Micronésia
md:Moldávia
mn:Mongólia
me:Montenegro
mz:Moçambique
mx:México|Peso mexicano
mc:Mônaco
na:Namíbia
nr:Nauru
np:Nepal
ni:Nicarágua
ng:Nigéria
no:Noruega
nz:Nova Zelândia
ne:Níger
om:Omã
pw:Palau
ps:Palestina
pa:Panamá
pg:Papua Nova Guiné
pk:Paquistão
py:Paraguai
pe:Peru
pl:Polônia
pr:Porto Rico
pt:Portugal
kg:Quirguistão
ke:Quênia
gb:Reino Unido|Libra esterlina
cf:República Centro Africana
cd:República Democrática do Congo
do:República Dominicana
cz:República Tcheca
xk:República do Kosovo
ro:Romênia
rw:Ruanda
ru:Rússia|Rublo russo
ws:Samoa
sm:San Marino
lc:Santa Lúcia
sc:Seichelles
sn:Senegal
sl:Serra Leoa
so:Somália
lk:Sri Lanka
sz:Suazilândia
sd:Sudão
ss:Sudão do Sul
sr:Suriname
se:Suécia
ch:Suíça|Franco suíço
kn:São Cristóvão e Nevis
st:São Tome e Príncipe
vc:São Vicente e Granadinas
rs:Sérvia
sy:Síria
tj:Tadjiquistão
th:Tailândia
tw:Taiwan|Taiwan (Formosa)
tz:Tanzânia
tl:Timor Leste
tg:Togo
to:Tonga
tt:Trinidad e Tobago
tn:Tunísia
tm:Turcomenistão
tr:Turquia|Lira turca
tv:Tuvalu
ua:Ucrânia
ug:Uganda
eu:União Europeia (bloco)|Euro
uy:Uruguai
uz:Uzbequistão
vu:Vanuatu
va:Vaticano
ve:Venezuela
vn:Vietnã
zw:Zimbábue
zm:Zâmbia
za:África do Sul|Rand sul-africano
at:Áustria
in:Índia|Rupia indiana`.split("\n").forEach(l => { const [c, n] = l.split(":"); n.split("|").forEach(x => { BANDEIRA[x] = `assets/bandeiras/${c}.webp`; }); });
function bandeira(nome, classe = "") {
  const u = typeof nome === "string" && Object.hasOwn(BANDEIRA, nome) && BANDEIRA[nome]; if (!u) return null;
  const i = document.createElement("img");
  Object.assign(i, { src: u, alt: "", width: 20, height: 14, className: "band " + classe });
  return i;
}
/* nome exato, ou nome dentro de título: "Brasil e China, frente a frente", "Para onde vai o dinheiro: Acre" */
function bandeirasDoTitulo(t) {
  if (typeof t !== "string") return [];
  const um = bandeira(t, "g"); if (um) return [um];
  const p = t.match(/^(?:.*: )?Brasil e (.+?)(?:, frente a frente| ao longo do tempo)?$/); if (p && BANDEIRA[p[1]]) return [bandeira("Brasil", "g"), bandeira(p[1], "g")];
  const f = t.match(/(?:: | para |^Pobreza em )(.+?)(?: e no país)?$/) || t.match(/^(.+) em reais$/);
  return f && BANDEIRA[f[1]] ? [bandeira(f[1], "g")] : [];
}
/* texto corrido com bandeira antes de cada nome da lista: "África do Sul, China e Rússia" */
const listaComBandeiras = t => t.split(/(, | e )/).flatMap(x => { const b = bandeira(x.replace(/\.$/, "")); return b ? [h("span", { style: "white-space:nowrap" }, b, x)] : [x]; });
