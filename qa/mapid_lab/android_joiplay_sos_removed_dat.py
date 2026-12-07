"""Exact private preimages of the 21 DATs the interrupted compiler removed."""
from qa.mapid_lab.android_integrated_compile_receipt import record,require

EXPECTED={
 "Data/abilities.dat": {
  "size": 30422,
  "sha256": "dc5a0519de615a43cd13b577b00048dbd78fd88248382b6e1d874462aa405591"
 },
 "Data/berry_plants.dat": {
  "size": 2788,
  "sha256": "383280968cf40fa62f311b4cd7b408544deb7f9acfd6f1cbc95ba3ccdffa86ef"
 },
 "Data/dungeon_parameters.dat": {
  "size": 706,
  "sha256": "294581e70355d469640bd594042dc6388a426fdb2469e3179a89caf12df4976b"
 },
 "Data/dungeon_tilesets.dat": {
  "size": 1202,
  "sha256": "fb3d0759bfc123c3820abbf80e2c1aac9ed0f47618856ebe69d7cc1be0359ed8"
 },
 "Data/encounters.dat": {
  "size": 156304,
  "sha256": "40b8e5428799d4157ad4c96d88d762a70bbd8d07d0c9221342cd13699b9a8548"
 },
 "Data/items.dat": {
  "size": 284663,
  "sha256": "9c5d51817432bbdeafc41736145750cbb7e976560e3b0d57a3a665609991a45f"
 },
 "Data/map_connections.dat": {
  "size": 4,
  "sha256": "9140c85f1b09e03f67249bac40beb16b5b512b8915f702f44937b9011ff7205d"
 },
 "Data/map_metadata.dat": {
  "size": 26486,
  "sha256": "761dfe5e33f78f51e76a1a44b3bfbd8b73020b8a00f39b91a3b6be214458aed6"
 },
 "Data/metadata.dat": {
  "size": 453,
  "sha256": "790b7ecb589bed279d5845f75bc20e7b287309d5bc75aff1a71f44744149c4fd"
 },
 "Data/moves.dat": {
  "size": 249702,
  "sha256": "69cd42ad0bc64d695ca9f2b06fd80d779a8a51a84a472877546f323a0fc66296"
 },
 "Data/phone.dat": {
  "size": 3354,
  "sha256": "846139d44c62d24a1a01bd184ec0df1c75734af13426a82e5c86cd17ae25d5fb"
 },
 "Data/player_metadata.dat": {
  "size": 3204,
  "sha256": "329fcb972bef5df8b816cc0b46acd1a8a56808343efb51b8d67fdf5c15d5f1b4"
 },
 "Data/regional_dexes.dat": {
  "size": 22059,
  "sha256": "3c574bcec648e2a3244638dc69035076a5d698033bf7f692bd1c4e3b4cd308d0"
 },
 "Data/ribbons.dat": {
  "size": 27335,
  "sha256": "53501cbf4bcbca81e1c4efff7f6d6c7e1af219044459e76d765f206971910c53"
 },
 "Data/species.dat": {
  "size": 1530344,
  "sha256": "8769ffd9f6e7da1075f06d2ff848a2445e878ed174d36dcd294c775e999e7ad3"
 },
 "Data/species_metrics.dat": {
  "size": 153286,
  "sha256": "ba8e7bf4d9d68738bf8701e146379fb160b2cebb43577f31a4b11b4f92870138"
 },
 "Data/town_map.dat": {
  "size": 15149,
  "sha256": "2bc9ec797f57d5d25c98395b2e925d4e06a00227e394c880067b1d84766050dc"
 },
 "Data/trainer_lists.dat": {
  "size": 354109,
  "sha256": "bf359b70ce118e6e78651b70929f1fbfcc6c67fe0d76038fe507d42a9695dc18"
 },
 "Data/trainer_types.dat": {
  "size": 71822,
  "sha256": "1078b3425c6e0387b6bd05cc4e0cb5f7d91db549019116707c27e59bc689ff78"
 },
 "Data/trainers.dat": {
  "size": 1305787,
  "sha256": "eca19dc7221d5e21887d2ac877bd80890b54187b51757d37a81ff8550a8433ad"
 },
 "Data/types.dat": {
  "size": 1611,
  "sha256": "83fbe864573813dde8b7186b0b87207d1f1bb7c749cfa778047dc01a3af1db98"
 }
}


def verify_stock(stock_files,read_owned,*,expected=EXPECTED):
    require(type(expected) is dict and expected,"no audited generated data to rehydrate")
    result={}
    for rel,meta in sorted(expected.items()):
        require(rel in EXPECTED,"unexpected path in removed DAT audit")
        require(stock_files.get(rel)==meta,"removed DAT is not part of the owned private transport: "+rel)
        raw=read_owned(rel,meta)
        require(record(raw)==meta,"retained DAT digest differs: "+rel)
        result[rel]=raw
    return result
