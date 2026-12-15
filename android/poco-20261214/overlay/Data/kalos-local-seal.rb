# QA-only native New Game admission: no writes, no installer, no Continue hooks.
# Loading the code alone does not activate Kalos; a genuine compiler must
# furnish the independently authenticated receipt digest and compiled files.
module BlueMapIDKalosStartSeal
  MANIFEST = "Data/blue-kalos-win-r04-native-boot.txt".freeze
  TAG = "BLUE_KALOS_WIN_R05_NATIVE_BOOT_V1".freeze
  SPAWN = [5000,2,1,2].freeze
  CHAIN = (5000..5010).to_a.freeze
  INDEX = "2a45c6a97fb8fd43e3d94fbfe045ce7c9fcbd30632f96f8892405774c0f788cb".freeze
  EXPECTED = {
    "Data/MapInfos.rxdata"=>INDEX,
    "Data/Map5008.rxdata"=>"0a60c0950ff5f68f4ba9a56d77e39dac5d18df5abb86e93fa63059ec503efc50",
    "Data/Map5099.rxdata"=>"60d50391aa96e697d3b8c6c60473a8861550143ccfff674dc765bb127f60bcd0",
    "Data/Map5109.rxdata"=>"fae12b92b0cbe348c2cb810465f151e5b42dc1a08ad4c056198596778e2bc2d6",
    "Data/Tilesets.rxdata"=>"913d55c3bcef9bde10abc5298b4cab8f0c18b264137e3bd3a0655bfb35025088",
    "Data/Map5022.rxdata"=>"388dff5bfc9051edab1268d35e0169d7e2344b7ee67d396aaa25407b0c433163",
    "Data/Map5071.rxdata"=>"9be5053344ce84b87639a609e5bb28c468109ccba0ad60769144c6d31c60c33b",
    "Data/Map5110.rxdata"=>"e3760105218c4cc31dc446133d6e374fc2614cdf8afb8d29636f185179475699",
    "Data/trainers.dat"=>"be0698519ec672aeedd5166a2f546c6aee87758cb11b322eee40a11f2d15defc",
    "Data/trainer_types.dat"=>"c1bdfc1e46b991d2304d889ff28d2ffd04aa3297777eca3cff667a4592d239af",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"=>"4f40d80445471f8a4818483f7f27426e0894a21cc9510fd7d8c6e45ac4ee263b"
  }.freeze
  REQUIRED = (CHAIN.map { |id| "Data/Map#{id}.rxdata" } + [
    "Data/MapInfos.rxdata","Data/Map5099.rxdata","Data/Map5109.rxdata",
    "Data/Tilesets.rxdata","Data/trainers.dat","Data/trainer_types.dat",
    "Data/PluginScripts.rxdata","Data/blue-kalos-opening-battle-ready.txt",
    "Graphics/Tilesets/QA_Kalos_Win_R04_Approved_V2.png",
    "Graphics/Tilesets/QA_Kalos_Win_R05_Approved_V3.png",
    "Data/Map5022.rxdata","Data/Map5071.rxdata","Data/Map5110.rxdata","Data/blue-kalos-post-viola-ready.txt",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"
  ]).sort.freeze

  R06_PACKET = {
    "Audio/BGM/Blue_Kalos_Battle_Flare.wav"=>"7975c7f6f88f6d89b883aa1e86f22f9b791c7f9357374cbfd5cdd27c7a3e68eb",
    "Audio/BGM/Blue_Kalos_Battle_Gym.wav"=>"e79d3006a56ebaf01167137d95088e6e8a7e2b716d317f042818be17f043dcfc",
    "Audio/BGM/Blue_Kalos_Battle_League.wav"=>"6a3a6b3a84f8c05354b48c485eeacd9d3bce13c78844b16c69dc3cbc5b8af401",
    "Audio/BGM/Blue_Kalos_Battle_Legendary.wav"=>"b8ee0469d24387362f49e2058fbc8468c6a1b7bf90cfe46547a692ecd00d4f93",
    "Audio/BGM/Blue_Kalos_Battle_Trainer.wav"=>"6e0786b5954da031d037d3bc0320ac35395ea1350f36f8a82cf96816403a8d7d",
    "Audio/BGM/Blue_Kalos_Battle_Wild.wav"=>"967af745c453b0c3401a4906c26d9ffe651ddb1f8fc6408372e9acc963cf7889",
    "Audio/BGM/Blue_Kalos_Cavern.wav"=>"5389a07872520fd5510ae46f57e2f2e8e28dc5ab0deb343b44a3d049d2dcbde3",
    "Audio/BGM/Blue_Kalos_Challenge.wav"=>"a4d03cc01bf5d8b700074701ed0add3a0c227a7b7b38d95ff9333014005c2704",
    "Audio/BGM/Blue_Kalos_Interior.wav"=>"0228ff290711960e072610b177a01b038410929209bbe9b0ad859b884aa95415",
    "Audio/BGM/Blue_Kalos_Route.wav"=>"a75af97bf665bf62399f38f4c5107b210ff881027f8b14ce664ffe5a82c48bb0",
    "Audio/BGM/Blue_Kalos_Town.wav"=>"413b2b86eda3090097fca12928d64de0cb1f3c3470e0243fc01b56b88c82a241",
    "Audio/SE/Blue_Kalos_Mega.wav"=>"c0b34e498cc7114f22aec79d5932775deab0473e5a808d9d3156708097b5c4fd",
    "Data/Map5000.rxdata"=>"d4d7766f2895a944e3edba8bbe99ce211508de4ee23d6cbe3bb4121aa61a741b",
    "Data/Map5001.rxdata"=>"95d3a6e82307e0d174d6884124bf4f97ef4b7ae3d4d7d7072e1c2242140a604b",
    "Data/Map5002.rxdata"=>"05637ed20bc7a3e0c4b269d086b74c648749f6b71def847de86dbced6f75ff58",
    "Data/Map5003.rxdata"=>"02df899fbe3166e0603615ad5fc4d93929fc1f5e014a4f343bbec763e0467510",
    "Data/Map5004.rxdata"=>"d6668a6754fd504bcd33eb652e8838029e1d861891aef2a2a9904d835c0f5d99",
    "Data/Map5005.rxdata"=>"b44399d05d481de9ddf3626bcc58f5fff168d95e486fb2d540ac23f6e04aba65",
    "Data/Map5006.rxdata"=>"ad05e0a640b55ed2589771d8dbb5c2ac49caa2df1aa43fd79851e06024bc6a4b",
    "Data/Map5007.rxdata"=>"06460045b956d781a125c2cb7dadc2ae236001f1ace6660c091249be9800d674",
    "Data/Map5008.rxdata"=>"6c5e7a500bea7ec8ffbd4d5c7bca3db4d01d551c711d91a650177a1b716d2152",
    "Data/Map5009.rxdata"=>"7196110d9a423a9c67ddac979800b1ab59ed9367029c49bcdafb1e700284b7dc",
    "Data/Map5010.rxdata"=>"c2e388f46c9db31d0c7b2efc5cc0b2d989cbc649cdec01ae501fc44a59db27f1",
    "Data/Map5011.rxdata"=>"f464fa9edd8a1216a89975e297cbd943e3cbe0b29ce14b5d092d5a8a544276c8",
    "Data/Map5012.rxdata"=>"fc042b9073b9dccfc1a0217596798c5b4cbdab51faa271f89cc51d28b86ba3ec",
    "Data/Map5013.rxdata"=>"7b81958cd7df7b211c585d37e8dcbf6d94e5555dc1eb022d4ab40b1faf8c3e5c",
    "Data/Map5014.rxdata"=>"749705d5e4a2f9da2e5a17dc7480fb9576541c0d363d96cd9120162ed8780c44",
    "Data/Map5015.rxdata"=>"ebcf69b10da03a7914a3e78ca0ebc7d9ead085425191933acdc59b5b883d1da0",
    "Data/Map5016.rxdata"=>"ff2c80a327e31a06bf279cf0db2c763922881fa35c7db662108c272f8c0990aa",
    "Data/Map5017.rxdata"=>"ef271a76e14227b2c26073c584df7851395583e2a52ca8127e7ab67342c11699",
    "Data/Map5018.rxdata"=>"89689df4f680683eb66a5963742d7f8d9a429090ec93cbe1b2608339c3d50528",
    "Data/Map5019.rxdata"=>"66fc553a1feb3611a9c084c576ea637226a752034242b4a6a8182f86161ed736",
    "Data/Map5020.rxdata"=>"b2696bdf2afaa2620587dfdbe9f28afa6fbad01cdc5efd0abb5c0b6a6998a3b2",
    "Data/Map5021.rxdata"=>"5584ec4dcef5f57e285c56d3cdf57a00b0e2762625eca13c1f53873e3afe5cc0",
    "Data/Map5022.rxdata"=>"b53a9cb2d0dcc5d016aa5e5873e386a3ffc98991d58df20eec5ce662c55516ba",
    "Data/Map5023.rxdata"=>"2f7551292e97b2d8480f7818dc429e13505277192e3b585abe95e71443764e30",
    "Data/Map5024.rxdata"=>"c1b7d3d288c8e58e1db1587ddc0f526c8134f8879a22c9f137bbc719c337a0be",
    "Data/Map5025.rxdata"=>"e40df7cd755e96abe9ecb68f96ae18de5183ce27f8c323e7eaa435ebdf48cbc0",
    "Data/Map5026.rxdata"=>"7080884a5abfbec0bf9365ba79764dbeadfdaee1992101ab9b57b120c4370eea",
    "Data/Map5027.rxdata"=>"62a8daa8faac186cb7855a0038ef50eff6a164b986d734ed8323fa14573d3612",
    "Data/Map5028.rxdata"=>"7447fea0a3d1d310fd10f67420a7bc1c033df34ede5da55df0d2e1659d321233",
    "Data/Map5029.rxdata"=>"8da0faa813a7fd2967439d73e297e15c000226a4ca6b08e953bea277e9953bce",
    "Data/Map5030.rxdata"=>"5dc903689abae0206cc9ff43fac28dc3cb1c17c7c5341bbb05f3776411093eea",
    "Data/Map5031.rxdata"=>"669477e7900ece068bfc01d42a8eaaf4e87c2151916a11d248d61eb02332836f",
    "Data/Map5032.rxdata"=>"7d0ebc7498999fb623204e7c19c5754c2c568ae68f4f565bee0bb3c0500ca624",
    "Data/Map5033.rxdata"=>"7c02ce0e5a6881dc7922a3241b4c7096969b4fb916b267d4c1ebcf41deab56ee",
    "Data/Map5034.rxdata"=>"fb188544987176ca10cc2e888372bf062d81a859c0816b32f33d32709c4106fe",
    "Data/Map5035.rxdata"=>"fb4d516eb3dce22beac1fb1d42b46991ffbba4d728bce18bb790e63583307e4d",
    "Data/Map5036.rxdata"=>"d326e67e31d7692bc001498067fcaeabb1f5f11a3de63c35b6a336966b2271fa",
    "Data/Map5037.rxdata"=>"38d625a30c52246bb848740bba69e2266305a6814db30ebe24c05318549ef866",
    "Data/Map5038.rxdata"=>"d5a9a00098cd939ac80a5b46ddea546ac5d1be41fd787b5a50a5d92fe2ec7d9e",
    "Data/Map5039.rxdata"=>"aa7bb2723f915f8c016d98bd06bbecd4d0c25c71aed36b6f47a281024ef23b4e",
    "Data/Map5040.rxdata"=>"adbc798668bea3a74bc4afe50c2d057ec55e6e19c58aa5bffffffa4fae88f508",
    "Data/Map5041.rxdata"=>"840fcb3d52b882c35f63918486246d220e4f00949b989a9baa4ab737f093d4fd",
    "Data/Map5042.rxdata"=>"9a3fa8bb553621691b453be19461939fc6c616e85c36319b333997433293355f",
    "Data/Map5043.rxdata"=>"b5923d17e1061af6906752a11faf82706638095143f6e894d8fe83e03f5dadb8",
    "Data/Map5044.rxdata"=>"ed46447f9327b7c484a6f0d836018309ecd5d58dc3475c2680bd512526790816",
    "Data/Map5045.rxdata"=>"96f55878ee628bf3076dfa3c4c8f0384bdeab55eaba6c2e99f49bbc5e11f26f9",
    "Data/Map5046.rxdata"=>"09ed667030d668d41d8c56b3ce0ad3bd96960c81ea556522ecfd6453937aa1f0",
    "Data/Map5047.rxdata"=>"6eb834803a191a59a69bb2ab2c1e7fd36d7549993aa723a0009a4315b73ea8e8",
    "Data/Map5048.rxdata"=>"01d2f4aaea757b065221d19df50da43ecc08ec87d844df01869c4c7ca9429441",
    "Data/Map5049.rxdata"=>"6f945ec46053754499855b45bbeb3dac857ed1b7989648a36b3af7c2cf7dcf40",
    "Data/Map5050.rxdata"=>"6f6fe8ce20771669342ae4bb25630628bdd69d4194afd33aabf8cc1fa399e584",
    "Data/Map5051.rxdata"=>"ffa30456d1255e38b109f0dfbdc0c93339872343c12ce87cba8c61a0e771321c",
    "Data/Map5052.rxdata"=>"a6f96109f2f04d175e60ec7dce50def8a448325401996c20669b64d523175986",
    "Data/Map5053.rxdata"=>"06edb00a197a9ea99617609743571254cff8993795c274749fedc80a6e70b11e",
    "Data/Map5054.rxdata"=>"0c96c1d5c53298bc1621698e6fa94bedf05a5a5098ce6a7f7461ab6cd51ff332",
    "Data/Map5055.rxdata"=>"e54821ca1a30821bf71fc63642babdc946efeb987310a30875de66c7a5429a9a",
    "Data/Map5056.rxdata"=>"02fa17f826f2e5a9519faec1ea0f49a48c3468546acfdd6b9d3a5809342a905f",
    "Data/Map5057.rxdata"=>"f773b81fe9c0e274b27e9528e49da1f90a333e261852121261d8341d4f6f7099",
    "Data/Map5058.rxdata"=>"ded01a95a5a3d5ef224e9a9d3314e3ae35742451d33ddd06b35a079a98d0fe5a",
    "Data/Map5059.rxdata"=>"7420a4603795faafa3b047af01c86496b0722f9148d318d96d98ac161b1555eb",
    "Data/Map5060.rxdata"=>"09edcd88548c64fb6c2c3c5555d5cc0efb4356f2f3f2464cb62f1caf78a08167",
    "Data/Map5061.rxdata"=>"51d27f8220ea1e86d52006666bf9d63233a525b08e286137faa0ca40084cca5c",
    "Data/Map5062.rxdata"=>"342724f7d73f0dbe7b5f15428ce1a2f0b32e51314e9eda8eeebe3bf839569605",
    "Data/Map5063.rxdata"=>"28ab0eebd61439aafa5bb2b290fc988209d5b33d8a0b52a44c5201c20d979a3e",
    "Data/Map5064.rxdata"=>"f02a5e5a092cfdcdd5c423b29fdce4e3539eb4a913acb9b1f9bdbf185209ea67",
    "Data/Map5065.rxdata"=>"02ebfa75d7f0d25fbda87a8fd2dd0f8cf28e7c72a70169b2d33e02e6111b130a",
    "Data/Map5066.rxdata"=>"b8795408936ed82d33f0a6e1e4e5c4a506950b8066d3972c7550323b70e8aabc",
    "Data/Map5067.rxdata"=>"26d4b74c62a435bdd506e99172f521b7312487a6abfae0a8e2782ac87959a941",
    "Data/Map5068.rxdata"=>"74312740e8c3843756fd17dd3e707105f4caf546925dd62223d9b3f54499cfa3",
    "Data/Map5069.rxdata"=>"30dd317583ba341133a509cd69b91ca585c5eb3033e5cf5c0784270a1270ca93",
    "Data/Map5070.rxdata"=>"8b63f0786a43186ea734278f8133621e47a1be03e8f235e6fbbaf831f45a8e22",
    "Data/Map5071.rxdata"=>"5ec615713ad111b891fefdca5631414360f8af58b8540c0a0f2815293552d8da",
    "Data/Map5072.rxdata"=>"f7fa563c8318e18543668eee234f89fff0075f868d62292a05bafccbd601b09b",
    "Data/Map5073.rxdata"=>"5f543830493582afa7c0954d245d71b25c67916c06dabff7e36c68e1eb8142e8",
    "Data/Map5074.rxdata"=>"580128009f026d386cad3a32555ad58b6cc4dc73463fa97abd7d3440874354a7",
    "Data/Map5075.rxdata"=>"bb3637cc6286ab3bf471f01d308319458e27cc51ddf0da4a35102ec0811c0685",
    "Data/Map5076.rxdata"=>"deece06ab567f88ddf61c865e0218b092816cb79020f67696821aba089755593",
    "Data/Map5077.rxdata"=>"c8ed75632689b59203900e834b47efe0572fc92c8cdd74702b09143781ad940a",
    "Data/Map5078.rxdata"=>"51d888dedd5fdd768cd39cc3a63c3e930831c33566582033fa469fbe99ab99a2",
    "Data/Map5079.rxdata"=>"4529f1dcbf40f123aa6fb558eaf26badd5894015c1c951d2bff7a29ade7e6471",
    "Data/Map5080.rxdata"=>"9dea88ecc35f9d6dd94395c39170e1df87502229555a66f3c7b4c638ab5ac1ba",
    "Data/Map5081.rxdata"=>"b9fc19cda6c86959aa12f14b159026d6db03b5a6b6603d77373c218e884f40c4",
    "Data/Map5082.rxdata"=>"01d1ef3dd6a70dd9b0795236756bb5d14c7e7c16c348ebe630ab4a58f0999ec0",
    "Data/Map5083.rxdata"=>"b81eed29acb6a8145db89287a124a3344a3da68df1ae4d04f63dccd785ff6f1c",
    "Data/Map5084.rxdata"=>"db632d8b18718d5add395e1a8328f15f6b1f0e6335e056867747c4e8eff76e9f",
    "Data/Map5085.rxdata"=>"d0213a230fba0cfec500d9223f55b1a895ffedd43ceaf3ff0cc8886b5dd0e32e",
    "Data/Map5086.rxdata"=>"b67d8e63ba04cd5590ff6af01ef0e36be8e7c6852dd055f287100474eaa20640",
    "Data/Map5087.rxdata"=>"c4d39576a3f169a4648a9892abf48db501ba1620a8276ba150741432856bdfd1",
    "Data/Map5088.rxdata"=>"3c04f79b32322453791597512386c5178f5654669635267e5583a8b379738a28",
    "Data/Map5089.rxdata"=>"1ab67197a1caf69e2320ad501687096344adfd3e6c63e15df9141b1a19fe2f7a",
    "Data/Map5090.rxdata"=>"e4301c384bae1f88ed718492d2d068688ecb22803bd4c6a28ea7f9fb34cd910a",
    "Data/Map5091.rxdata"=>"8592960e2b70e34edc478d7658644b872f2252c7596ef4a3a3765560ecd1fb07",
    "Data/Map5092.rxdata"=>"54494fd9846d9534c9187b1f99c90cbd8625a04e78211a3f25b77b99b0347c8c",
    "Data/Map5093.rxdata"=>"f552b711ea11bf643ef5e5296c78d4192a65f2d4ef90264a46d23beb98491491",
    "Data/Map5094.rxdata"=>"4c31160ec11cea6a0b9afefe0d007d44344dccc00e3111711772a18feeddc991",
    "Data/Map5095.rxdata"=>"f28b0e0b0b0a9530ab095f163aa6da2c6fedbcb2cb7d7ee5d921ee53d98f205c",
    "Data/Map5096.rxdata"=>"12aadfbca3b8ae7fd3a6f1acc5f4f6c192350dc255ebc817a339a4359e4ef5ce",
    "Data/Map5097.rxdata"=>"ecb714bd13488c3a13154a5afffacf2c6b04026030f962bc9d339c66e6a8a576",
    "Data/Map5098.rxdata"=>"6b54936beb779b2fb8b6dc71bbe05a8ed42204477b13c8a52296eedcbdf5fb78",
    "Data/Map5099.rxdata"=>"bf99a1819193022cb6b0604b0f89c7ddc7a2990d5b865cf3db4c772a6b1f536c",
    "Data/Map5100.rxdata"=>"1596ba8faa4ebb9698a0b7d0396710a02599351fe54346e5c81595d86a2f8aef",
    "Data/Map5101.rxdata"=>"89b30eabfd773dac1b128def25aa4df9ed9abdaa816bc58ccfd12ce053902877",
    "Data/Map5102.rxdata"=>"d933d9204376c94a088e5be30316d5a00e9be8d4468418bf776e4d00e6c1cafd",
    "Data/Map5103.rxdata"=>"dae7c97d48bc69a32b96b11c30d48b2fb182cf1b812303ac40fe321d8828800d",
    "Data/Map5104.rxdata"=>"6cd2bc1db4d0f76958b28cf18793598a15a02eb56ae8b96434817bf6d584dd67",
    "Data/Map5105.rxdata"=>"9b3ee856047f1bf2d1a70521f1d2e697f54ec1f6f1dcd1e73a4dfd900f35fe6d",
    "Data/Map5106.rxdata"=>"48f2456bc14ff4b7bfb4fc9dd63996da42db41d42c09cbeeea397d35a6c9545d",
    "Data/Map5107.rxdata"=>"7428a7804492e15000f735de6447023fd2e4556d7bebeaf3f8ed3883c956ea30",
    "Data/Map5108.rxdata"=>"6523f583938c51e773f28911d2578ac43054c434ac14909fc06849d17f291a55",
    "Data/Map5109.rxdata"=>"8a8e9018e4b96030453d294eaaec2a93941606239e9a58446d0e5b6c13d099fd",
    "Data/Map5110.rxdata"=>"19fc14ce17e7c30a10679e8758a42df010e043ac97c52ed8aa73addf49ac9fa3",
    "Data/Map5111.rxdata"=>"73bf80f2c8fda4617071305a39b2c3216189e8965d6d652679269d1d1d786609",
    "Data/Map5112.rxdata"=>"46a67899c217bd8d20af1f4d9b676c6f497b3e3d732da94ab4adac5fb8019281",
    "Data/Map5113.rxdata"=>"802ba86f5016aab6c55dc2cc7e7fbf5a46ec59cc387e590b7bb5134c59804f5c",
    "Data/Map5114.rxdata"=>"431059edf2305dbc522882366d98dcc757796616beb431385a4f0b14fe9eb106",
    "Data/Map5115.rxdata"=>"f5f2d9bc3c64e9ce24951e390759876337962d4cc79411a57000c64f069e03bb",
    "Data/Map5116.rxdata"=>"c187aaed5603106e45feba9fcf54d2ad76f004ec3b62961a203132c81c236848",
    "Data/Map5117.rxdata"=>"bfdaa5a2160dcc4d7aca63fa56af7e9a9946502b29a0044fbc7955eb48c44650",
    "Data/Map5118.rxdata"=>"c312c1c049f085ee6eda84a54e36e6da85093f80dcd7a80f6bdc78f7d4e2f28b",
    "Data/Map5119.rxdata"=>"4381f2b7e57b0ba95a67b40043ce03982f1afd4d8833139f0ec87b3cdeab1634",
    "Data/Map5120.rxdata"=>"b549585fa0346c00eb44d23664cc1814fcdeacff97c5ecf60e6223e7ab022eb6",
    "Data/Map5121.rxdata"=>"2388ff1ab851f40e04d4af0511f85b07c2e92e10ac31e272ee1b965ea69cfac1",
    "Data/Map5122.rxdata"=>"b97ecd50d3577373220fad924ad48b88854588da1fdc20a0360a9fdd7bd540db",
    "Data/Map5123.rxdata"=>"c60fcb2ade4f0066cdc79949c746d80ac8e657c7e822a54b3dfd0a76831b3745",
    "Data/Map5124.rxdata"=>"a2e77f459c60f4f069a19e546abaeaf4e2d2de437db1661cf1262040697d46a4",
    "Data/Map5125.rxdata"=>"b7c30344c0e18442b655d78cbb2d1efd15acfae71d1fc57530235eca03721c16",
    "Data/Map5126.rxdata"=>"b95512aad75695d993e20c2321b0f78f1c05d21411e3034bc1c769805f52d6e7",
    "Data/Map5127.rxdata"=>"b65ba9a5ae062efb53187156e644c880eed380a406e92dfaa448fc62fa5dfc50",
    "Data/Map5128.rxdata"=>"005054b7b375c657c10d3a389add743fcbf22177dd1b76cc9f8adc34f437ab32",
    "Data/Map5129.rxdata"=>"edc5ee759a798fb2fa96a6c8a9716e478ea41a222d19dff88a3d78cbdf18d469",
    "Data/Map5130.rxdata"=>"0481c97c5ca15e471165c9f4602719dc24370c353916c7aeea214e05a4a4eebb",
    "Data/Map5131.rxdata"=>"9b6dd51d0729baf3f59312365114af46c9a5f15681250377550971891d2f595e",
    "Data/Map5132.rxdata"=>"e83454ecf30c3a34ffba5dd41cb8fff40b3acc4c5009d8b76b2de8e82df1be82",
    "Data/Map5133.rxdata"=>"6a6a589fd78db948a0eb0f45f9d76872a5707afefe0f81b1fec9fd08bb6133ab",
    "Data/Map5134.rxdata"=>"bac5945e4eb3bebc2ce5b650dafc64ab066c57124dda0810a3720208db3cb29b",
    "Data/Map5135.rxdata"=>"845178b1c2e07951811641e44ec4df1505ef7f2e5d94e50d7ffebcbb47cb6169",
    "Data/Map5136.rxdata"=>"4e3ad74e6b7ee7f481400d809b9c5e63b118bf453fbfd23d1f4d841959703662",
    "Data/Map5137.rxdata"=>"647ca10aa148710bb2ce571adcfb806bf862575916fbb0f056befe1cedeb27e1",
    "Data/Map5138.rxdata"=>"cc39f60693f1255334c2e618462ba2e1e57f210f4268c2c727ea355d07c272de",
    "Data/Map5139.rxdata"=>"48f0e615720bc257f7eea802fbecd4e49c943487ad41da3113b32652a0fd010b",
    "Data/Map5140.rxdata"=>"b7cf2767ae0d495f2a996feb284759bb0bb1124e919f3a515ccb0d30de9c2615",
    "Data/Map5141.rxdata"=>"20cfcaefe1756503d384d52b5f8716aeee3e9a9b4e46e58f223a0da03a2a5061",
    "Data/Map5142.rxdata"=>"5e67f386e45d2a18d39c29c73ad5ac223fd9203137c20802c62b26ac27033d5a",
    "Data/Map5143.rxdata"=>"a0705950a6bbd3bff8f78504095f60e0b3a0918e052433f2a91a1fdde8883bcc",
    "Data/Map5144.rxdata"=>"9961e0fa7af7575150c0c7f06776c262fd59eb7dcf3caffed8f1ad4322961645",
    "Data/Map5145.rxdata"=>"534710ab00b6f51680c3a6660e625f4bd72ea9aad1600f1861234d00c5a45966",
    "Data/Map5146.rxdata"=>"9fe0c9d082565846ed60249e3eb1217bff5b558002adb9abce31fa4447f2e5ca",
    "Data/Map5147.rxdata"=>"1b5cfa66efe5582a2c69daa8b97369ba469a04c254bd4eccfea64654524368ff",
    "Data/Map5148.rxdata"=>"a8ac9e73c5ba8a4f92a048bf377590dba7e2ffa8dcf2486566c64220072dc8e1",
    "Data/Map5149.rxdata"=>"c18524f5cdf05c49e4a1d775d970f06db333128e2fcd478cc719ec61183f04c0",
    "Data/Map5150.rxdata"=>"a6d114fed80792c955d3489ab581eecd04780824fb21d45a4c7bef4b2a2c4382",
    "Data/Map5151.rxdata"=>"f025a99b2d5ebbba8ca5f933c9cc60f1ecb9693350ebc960af0adc81d56bbfde",
    "Data/Map5152.rxdata"=>"eb8146ecfd6a4389f637441a5bafd3541bbe06cec9b736e5285f1143f391d753",
    "Data/Map5153.rxdata"=>"36b8c9ac68f766e9aadeff3afc1d353ba343d46d0bec3ac9584166bdf4dbf6be",
    "Data/Map5154.rxdata"=>"6cbf7fa1f132cdf8ea9d3cfeaf3b8b693a1e1e1d628a0dd7dea76a16dc2ca27c",
    "Data/Map5155.rxdata"=>"2501c720ca3923b6f78bec6ab44d6512497e9abb14587e603692e2170eb41ab3",
    "Data/Map5156.rxdata"=>"9b32e810f927b3c33dd124df4788ffa1916d418df4fec9d55529a3237bc906cc",
    "Data/Map5157.rxdata"=>"6fc2096284ce8fb721f0bcfe91332414ef8263a63b0e8d4c0e7ba7a6ebd5f397",
    "Data/Map5158.rxdata"=>"1cef8e4abff585ec8f3e9b2268398a7bb76f9c6c84f3f1e7a322e9e2fc99e1f5",
    "Data/Map5159.rxdata"=>"f0447079bc3c55be60dc61c5609eaa70ec2a0123279ad9d8b9e05c00083c39e0",
    "Data/Map5160.rxdata"=>"701327987adcd932d7f3bdde762700eeafa21bb43554a01e7329b49c509dc6e9",
    "Data/Map5161.rxdata"=>"b096f18686a75e74869bfa3742cfd36ee883e410691152e46a98b5e287bd80f0",
    "Data/Map5162.rxdata"=>"5254baa0bd4fcb71efe0d55719a74619afdb312b013eff587dfdd89fc156aac9",
    "Data/Map5163.rxdata"=>"adeb6b0d4b23a3ba175c5a19b02e80aaa1f00c4e6d85277a6870d83aab1cf327",
    "Data/Map5164.rxdata"=>"f06ec1795a98fea63fd9a5b9973ba95c7c6c49686368d152cb6e1f5a7df1e4f4",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d",
    "Data/Tilesets.rxdata"=>"b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569",
    "Data/blue-kalos-anistar-mega-consult-ready.txt"=>"11ccde8c857d4b67672182617bcc9ee7cda05a4a496884f3f9e3690186085a3c",
    "Data/blue-kalos-anistar-ready.txt"=>"5255748a93dfc9ce7350062d0eee4e3db5bb8bc8e76b85ffd20b9284c4ffddfd",
    "Data/blue-kalos-autumn-routes-ready.txt"=>"cda178f34c413cd9c85a2c6d76a9d18e7e2103fe8722e0a59938f4c104dd7b82",
    "Data/blue-kalos-azure-ready.txt"=>"db88eb539cb4759a8bfe1dff47329084a97675668d1c22fef10c9a25fe0cdb7f",
    "Data/blue-kalos-ball-factory-ready.txt"=>"352d294e7c83ea9e7e958921abe49bdd9f3440ca36a7de905b05dcec4ece94b8",
    "Data/blue-kalos-connecting-ready.txt"=>"5081fd0c4b27fd9ebafc5b52099bb4d09e584ef3bb1b03cb6839fa9b809e2076",
    "Data/blue-kalos-coumarine-coast-ready.txt"=>"679a6a78ac85a70e64c6d1120627e04444272f0da8e2b21d8fd73eb7083a9956",
    "Data/blue-kalos-coumarine-gym-ready.txt"=>"0821857e4da71b5302a149b5d9a00c8ec00d218fbcb3ee3881f8ccb75cf5cca0",
    "Data/blue-kalos-coumarine-rail-ready.txt"=>"e74d56c63ae70aa8d2f6e1370145cfbaad588f70c1f149915d9f460c87dff08e",
    "Data/blue-kalos-couriway-ready.txt"=>"31c6184cbc5a25b3abc8ae92462cab9874e841974e05966666854ec46a10a490",
    "Data/blue-kalos-cyllage-ready.txt"=>"a5d148819a3c20f97e8d64f059f6c16ff4ec52d516ef9eaee7779ad542598e25",
    "Data/blue-kalos-dendemille-ready.txt"=>"186e669d753622ee9bbe26b816f4741b871eea6d5dede95358dd9749e83ad3f8",
    "Data/blue-kalos-final-routes-ready.txt"=>"3bec703ed33ae529dd5756790a99d76ffc8867b10cc3cc1429dda650fc89a0dc",
    "Data/blue-kalos-flare-hq-egress-ready.txt"=>"d93f4788b4e434a1b40436a097dccf03088c09b8751ccf8c2d1797c4b96fd1c0",
    "Data/blue-kalos-flare-hq-perimeter-ready.txt"=>"34304d0d22cdcb997a6afcb2388f2cd0d9f868f1baf6f7028459824bfad30c49",
    "Data/blue-kalos-fly-policy-ready.txt"=>"ef4e5e98d20446101986068ad31316d68526b96abd4c1cab87a4a8c29181befa",
    "Data/blue-kalos-friend-safari-preview-ready.txt"=>"4e5e8f8e33876e30d0fe44684a6e1ef4bd63f4f6a00196c2651823a29cc99542",
    "Data/blue-kalos-frost-cavern-ready.txt"=>"7b47fcc27b05ca1e7967b7947c670ec49a7a554f8e9c4c7ceec5cd25633123fd",
    "Data/blue-kalos-geosenge-ready.txt"=>"62b03f7d04860ad7c9be10c4d264e57ee94aeae1f66a33fdbeede76e1e9e9c53",
    "Data/blue-kalos-glittering-ready.txt"=>"5f36d8d74b47727e71307030760034be0a4ea97cf956915a2a08cee14da16afe",
    "Data/blue-kalos-kiloude-rival-profile.json"=>"47883f398b1ff11afb1eee1660ac792cda9af7628a44ed5e75748f71bb5343e7",
    "Data/blue-kalos-kiloude-rival-ready.txt"=>"61366f23535ac84b059ea2bdba456ef3d95b1ee44590516a33362f5fbd572300",
    "Data/blue-kalos-kiloude-train-ready.txt"=>"2c7a04431c567aa8775a598816ee85ce5349d103a1668ad8ab7913cbdf7dbb42",
    "Data/blue-kalos-laverre-gym-ready.txt"=>"1ffbe217eec1bd7d0b84d27356881f4eb2032f429ab9ba222e831eb1c798ad49",
    "Data/blue-kalos-laverre-services-ready.txt"=>"d8022c5986935cb374f205bf1e6cffbb5e9793c17a0740e548234c6647fc3105",
    "Data/blue-kalos-laverre-trail-ready.txt"=>"15f6232e760820794444b7adffe41e559ca742988ac3d292d6edad140034a814",
    "Data/blue-kalos-league-diantha-ready.txt"=>"2ffa7618b8cd7a2f5833df5ab24c5ae54537724ad69d67e10de47a7f7db51433",
    "Data/blue-kalos-league-entry-ready.txt"=>"ffa98b42786e4323963ae503c222d3feaa8f0a3f5a29fe6f800cfab77e38dd2a",
    "Data/blue-kalos-league-hall-ready.txt"=>"e6e0e660b174926e1874047cd2105baaf4bcc9e6393efe6b65d2f3a6362f481a",
    "Data/blue-kalos-league-wings-ready.txt"=>"cb16982f1afe0730e698c37cd7b9ed834a250efcce8b44e44ad968fabed5d835",
    "Data/blue-kalos-looker-first-case-ready.txt"=>"a29fd23a3fcc486946b10f8cd098d2aa2d4d7ce9d1ce09f8be97da75e9f2a11f",
    "Data/blue-kalos-lost-hotel-ready.txt"=>"000a3a704cc55662a8568823611caf5aa7980f4b10aad1aee7d761a09257025c",
    "Data/blue-kalos-lumiose-north-ready.txt"=>"d1529042be25246f847897db21043b2228b47db863b418553d6a4cc092fa59e7",
    "Data/blue-kalos-lysandre-entry-ready.txt"=>"6881516549324f037de2f9256b44effcce386c82e9c0c25bd9a32eddd708a42b",
    "Data/blue-kalos-lysandre-wings-ready.txt"=>"903b7c83ddfb485e39365f01078cc51701ab2c6f5ba2a8e37ba0ddce1ea86c6a",
    "Data/blue-kalos-maison-singles-profile.json"=>"7b473286071643ab6b3b970794ed8ee3d5076eec3300ab2a098122ba138a4298",
    "Data/blue-kalos-maison-singles-ready.txt"=>"54e175c1a78afa35d5e057199578353e488731a9b362981ce3821ba81032fb9c",
    "Data/blue-kalos-mountain-dex-ready.txt"=>"b36f6dac5cd6893a1970036388b44f68dc533bfc2ad7a0aa99a5b3e4ff05dd77",
    "Data/blue-kalos-pokemon-village-ready.txt"=>"a504059e24ec533010bf7deece822fc7756c30bcc5abc7fbd10f1a43bb574df8",
    "Data/blue-kalos-power-generator-ready.txt"=>"2ba159e89e2bc71207fca4f0c4b256ac59bbe6225e45c3fa4b2e719fd37a7cac",
    "Data/blue-kalos-power-plant-ready.txt"=>"9696a79539fc3d02f64bb959f32a8ac38cf6e52a7b73005ddc16f16c775e52c5",
    "Data/blue-kalos-prism-tower-ready.txt"=>"acb3c5a0ba1c442146e3ac6e6ddb7ba742acc487173e29cd684c2b00345e9edb",
    "Data/blue-kalos-r12-surf-ready.txt"=>"16b2e0b229c6cb9a2e51c11a8ac6b79b0a776983ba1aa566b5571d6a87a6d13f",
    "Data/blue-kalos-r13-dust-ready.txt"=>"dc352c4d9c62b983c7878cf13bfff9063dfe8909f2158a5f3e72119badf700a6",
    "Data/blue-kalos-r13-fly-ready.txt"=>"99b35d1f2b349fbfa029df523eceded5f6299409f76b1c78322fd3d15fde068b",
    "Data/blue-kalos-reflection-ready.txt"=>"b8e87c46d3ab8c7ce373ebcef4569fb9be9185ceb588146cc5ff67de0cf43386",
    "Data/blue-kalos-route-seven-ready.txt"=>"64e5fa9fdcf99b97b550dcc782b0d102029c1c0e38868bb9e495b8869cdca075",
    "Data/blue-kalos-route17-approach-ready.txt"=>"bcb0b229e6a7a8fd43facabc7483cd5be9152d62f8db6df42d745eb55d86633a",
    "Data/blue-kalos-sea-spirits-den-ready.txt"=>"4273c72b0fec81e3d29fd7498323d9b08b643ccefbb84ac41ad0f87e33bb6161",
    "Data/blue-kalos-shalour-gym-ready.txt"=>"ad83ab23c0b3f409b86dd703f1ee906f852f7632126c3a1f3c51174329a15d9e",
    "Data/blue-kalos-shalour-tower-ready.txt"=>"a922803ce9af4d94012b9dbf49dbad8b50b9661dd7a97275814e0b4e8224b9ed",
    "Data/blue-kalos-snowbelle-approach-ready.txt"=>"6263d1977c4bab154781667e97df961ebaebb18c42232695e1064ebaa5dc7514",
    "Data/blue-kalos-snowbelle-gym-ready.txt"=>"99e3d8fa7fbf2aa20da9a687be79298b6494a8eb4850de4346eefa31e97d3000",
    "Data/blue-kalos-terminus-ready.txt"=>"0c1d1ee116fafe0b437bbb4e2d09ed94ce374a49955896f216660c9dc67f944d",
    "Data/blue-kalos-tower-mega-ready.txt"=>"18ec533f5ff6d535d43f11bb4b75761fc16f6b36b7e2b95d0b933e5c1d9c7484",
    "Data/blue-kalos-unknown-dungeon-ready.txt"=>"28311944d0893f70c05bdb5fda28456fc617de278793fc4f51ed77ea395a73ef",
    "Data/blue-kalos-victory-road-ready.txt"=>"3fad089ff1f6c19b3a55924a038cdc6c94779b550aabea6d4cf8745f381219b9",
    "Data/blue-mapid-kalos-battle-audio/KalosBattleAudio.rb"=>"374123efe20fc026f74cda4493239fa42d536007135db8e15d2f6aa2755001c2",
    "Data/blue-mapid-kalos-cafe-soleil/KalosCafeSoleil.rb"=>"c0d6d3a8b536205bcf2cfd490b88cb5a62d422df99dca934bd2cf60facdb1664",
    "Data/blue-mapid-kalos-central-dex/KalosCentralDex.rb"=>"214285aa83e72ac086d6fc7b8968b199f7578ee0b3e73c350f6dd69f936bcfbe",
    "Data/blue-mapid-kalos-coastal-dex/KalosCoastalDex.rb"=>"25ee7cdd14ae554cf4ab0a683409c1f3210ac443680c33be2b81aadca64cd8c8",
    "Data/blue-mapid-kalos-coastal-dex/KalosCoastalDexInstallation.rb"=>"ae320a93b5e8e54cf5aa19cf79c7ca91361aacb55f47935a9e86b0b8a9cf23ee",
    "Data/blue-mapid-kalos-coastal-dex/KalosCoastalDexOrder.rb"=>"3c6bf65337ce67768406923736fefcef97e1a8ec300c1261fc352bfd50def9a5",
    "Data/blue-mapid-kalos-coumarine-stage/KalosCoumarineGym.rb"=>"eaca95ddadd10962a140eef0694ddda332cefe5a8f9315be08f40f805d43ac2d",
    "Data/blue-mapid-kalos-coumarine-stage/KalosCoumarineRail.rb"=>"14bd1eec8c861344a0ce160252f488c69be68a640bc62cf50ebae2cbbd8ccd5a",
    "Data/blue-mapid-kalos-coumarine-stage/trainer_types_kalos_coumarine_gym.txt"=>"7b3fa689d0d03d0960f79e129f777c7dc516155c38dc7ed501c2b112358fef14",
    "Data/blue-mapid-kalos-coumarine-stage/trainers_kalos_coumarine_gym.txt"=>"d00ccd059949b5f3c70a14b69c79ea4477ca5e9411b666f45947eef64257a086",
    "Data/blue-mapid-kalos-cyllage-stage/encounters_kalos_geosenge.txt"=>"5775363b9f1caf7d1d38c50a451b9f82d38e6262a77eb9dfcb6fff597b544570",
    "Data/blue-mapid-kalos-cyllage-stage/trainer_types_kalos_cyllage.txt"=>"b251a708e9d103f7b5cdb516c92fec96564822b856078b63e2c4b31690694873",
    "Data/blue-mapid-kalos-cyllage-stage/trainer_types_kalos_geosenge.txt"=>"91dc1b88b428a004aaeb350c6b5b13363ff6c8b9062f907760c0b26f379abaa0",
    "Data/blue-mapid-kalos-cyllage-stage/trainers_kalos_cyllage.txt"=>"a3d4585c7826cecbab01f704e2e15b430644949b13b44630b2f61abacd02c163",
    "Data/blue-mapid-kalos-cyllage-stage/trainers_kalos_geosenge.txt"=>"a015b13bd2e2ef4f56a4501578737de5d3c538683168e1e0694cce4eee871967",
    "Data/blue-mapid-kalos-extras-stage/KalosAzureBay.rb"=>"863670d239d9c3f54f7e3c7b42fa9922db994699ef255fdf91d832d7706ba704",
    "Data/blue-mapid-kalos-extras-stage/KalosSeaSpiritsDen.rb"=>"b5d1842039385a62b1e513c9dcdcde3098a1f8878968bc2356d3052487b57854",
    "Data/blue-mapid-kalos-extras-stage/KalosTerminus.rb"=>"342310461c630ded9213c2b4ff8a1f4d0b622f86142aa504cd99e16635be26f7",
    "Data/blue-mapid-kalos-extras-stage/KalosUnknownDungeon.rb"=>"3b3b9faf140af5b1e5d6b4f3b13db3e7aa0b35b705e3c3186935b065cf9d85a9",
    "Data/blue-mapid-kalos-extras-stage/encounters_extras_x.txt"=>"8e4b21bbb8245760a5ce6098e97c266b40380be9510e66a54575755ecceadab2",
    "Data/blue-mapid-kalos-extras-stage/encounters_extras_y.txt"=>"1f58a16b293683718f707ca450e7e4d3b04c30ec2bd44c18e6f5408c3c1ff827",
    "Data/blue-mapid-kalos-extras-stage/trainer_types_kalos_azure.txt"=>"b3d71ffe6d99f4890ec795e5095cbfb7c0cf246c2e18a775fa40cf0e8b7ecdc6",
    "Data/blue-mapid-kalos-extras-stage/trainers_kalos_azure.txt"=>"9b3e9f1319c946756060d42e0af1ea7f6048898cadb8d71c800ad412d35ba992",
    "Data/blue-mapid-kalos-field-audio/KalosFieldAudio.rb"=>"d4d61fd20a1fa77528366474424dea96753448cfe71b187212409f748abe30b4",
    "Data/blue-mapid-kalos-field-audio/maps.txt"=>"cc0bb24ad479868264381b61e7220b5433670a24959fa5ad3802cd22909d1e50",
    "Data/blue-mapid-kalos-field-cut/KalosCutCompatibility.rb"=>"24072c16e136588a9a37b4931e02fb1b5c62959fd0ef1cace83ca591fe9a5e2b",
    "Data/blue-mapid-kalos-field-cut/xy_cut_species.txt"=>"24fc9dfbba322b57c511678f24b724d3562659cfcf0147324c03f1eb5370ebfe",
    "Data/blue-mapid-kalos-final-routes-stage/KalosCouriway.rb"=>"8f5910f3c2e38e117a74e96553b4173cf17d95c6e57413621a1a4a669d9ebb30",
    "Data/blue-mapid-kalos-final-routes-stage/KalosFinalRoutes.rb"=>"deb69fc694296f869ad08189ffd60be0f2f75431ca5096a74f1a753320661b49",
    "Data/blue-mapid-kalos-final-routes-stage/KalosPokemonVillage.rb"=>"be540b3cae5b7c8ee309a85a77d00f97edb6d11bc1201f12a8bfc8cb37da841f",
    "Data/blue-mapid-kalos-final-routes-stage/KalosSnowbelleApproach.rb"=>"11b39ca6b42c2667475550deff84c18bcac76e6f27924bdffea70d9c78762e22",
    "Data/blue-mapid-kalos-final-routes-stage/KalosSnowbelleGym.rb"=>"a22d95430dff0ee09141bbc39a16bce102175bb085d793dd23f26486465fd671",
    "Data/blue-mapid-kalos-final-routes-stage/encounters_final_x.txt"=>"fc1d3a7a75f9907a664e0d74462c6fbf5793952a44cb72d0b446e4331be24504",
    "Data/blue-mapid-kalos-final-routes-stage/encounters_final_y.txt"=>"f5922604a43d077724d099b6d7bab69d2a63e262894f0eadf499957ed730e740",
    "Data/blue-mapid-kalos-final-routes-stage/trainer_types_kalos_couriway.txt"=>"b13e4a2ab9109255657fa7d3d6fa03246460107bdcb72d0bff3ba18daeb193d0",
    "Data/blue-mapid-kalos-final-routes-stage/trainer_types_kalos_snowbelle_approach.txt"=>"fec40b2651a40394b5ea9714a33fa43f87a3605e7bfb320ec4da9793471997e5",
    "Data/blue-mapid-kalos-final-routes-stage/trainer_types_kalos_snowbelle_gym.txt"=>"658f7909a7bbbe6ad2fdeb43447c19ee3be5c8ed2c73d485eaed3fde86be13a5",
    "Data/blue-mapid-kalos-final-routes-stage/trainers_kalos_couriway.txt"=>"b0e02be529bb52117c78696c51c5d5d1d14f8e445255da616571c5a589e90fcb",
    "Data/blue-mapid-kalos-final-routes-stage/trainers_kalos_final_roads.txt"=>"ebd060e46950deea330dc0fb8101ab8d76ad438d8b84f6e08a30fbed917fea6c",
    "Data/blue-mapid-kalos-final-routes-stage/trainers_kalos_snowbelle_approach.txt"=>"44c459fc2761fc1bff257487ae74a093bffb5708f41eb7b210de4a592fcf05ec",
    "Data/blue-mapid-kalos-final-routes-stage/trainers_kalos_snowbelle_gym.txt"=>"6a02fff2b3aed576a6f90d5ba00af57cec21e907433c36e2fd58cb41d82db23d",
    "Data/blue-mapid-kalos-first-journey/KalosFirstJourney.rb"=>"1b4ba5a0802e0b4d58d3d3712f98dd5f3f1035088fc30bba25410e27898b2967",
    "Data/blue-mapid-kalos-first-journey/trainers_kalos_first_journey.txt"=>"638d512b8f649dde0a5bd455f521116f75e3552791e2c0945f44920f2da3b9b0",
    "Data/blue-mapid-kalos-fossil-stage/encounters_kalos_connecting.txt"=>"077924e86785b3a1163be76d2e71c42b2d6d021ec5e735dd4b1226288426956b",
    "Data/blue-mapid-kalos-fossil-stage/encounters_kalos_glittering.txt"=>"51456ea6d2cc7fd56436fc07b6ed5e26f98a6b7500ce9b652730d9b42795fe11",
    "Data/blue-mapid-kalos-fossil-stage/trainer_types_kalos_glittering.txt"=>"3eec76533389e16355f15d21511820e630b13198a5ed9033fa5ebba26906aa13",
    "Data/blue-mapid-kalos-fossil-stage/trainers_kalos_glittering.txt"=>"7302df00d1f2f7c21f2581cfb1ace5fd07da89c430ee141dd7d749130e82b892",
    "Data/blue-mapid-kalos-frost-anistar-stage/KalosAnistar.rb"=>"adf5d3b5db66e5925646daf74aab1cf689cadc71a04163e6ee1f642ada137dd9",
    "Data/blue-mapid-kalos-frost-anistar-stage/KalosFrostCavern.rb"=>"78a7543c8ca7360b298548c7618ba81d52451eb0a380c4d37bbd0812d155d7a2",
    "Data/blue-mapid-kalos-frost-anistar-stage/KalosMamoswineRide.rb"=>"6b1beb17a302282bff16cfb068a279667a167cc0bfed0ebdbcd0a315969df03b",
    "Data/blue-mapid-kalos-frost-anistar-stage/KalosRoute17Trail.rb"=>"bd24481c26eab7b757c614df990994051f93f1f8db63d97e89625c82bcbd4b85",
    "Data/blue-mapid-kalos-frost-anistar-stage/encounters_frost_x.txt"=>"1914cfe3b9ab3df574a461f3fafe300aff74a0ffa39ddc26952c16a657ef62c0",
    "Data/blue-mapid-kalos-frost-anistar-stage/encounters_frost_y.txt"=>"774a90c8303892253d996c074b5d9cce9e156032d433303e2ffd13bd32127515",
    "Data/blue-mapid-kalos-frost-anistar-stage/trainer_types_kalos_anistar.txt"=>"7b11d13d2009994fc3fe18e05296a5604a8bf3181b221fbade9d319b7c02b48a",
    "Data/blue-mapid-kalos-frost-anistar-stage/trainer_types_kalos_frost_cavern.txt"=>"ff9a0e5c25802bbe1dacd71149497aeb0e67c561f1380f73e8e608e605666f45",
    "Data/blue-mapid-kalos-frost-anistar-stage/trainers_kalos_anistar.txt"=>"2c58f71325453d7e975d618be10e534d0a728276c90c19721ba7871f06144d50",
    "Data/blue-mapid-kalos-frost-anistar-stage/trainers_kalos_frost_cavern.txt"=>"f1fe78bb6eb5105f5346b01a0e5ac55c87a198a927f7828807acac5d7e1359c1",
    "Data/blue-mapid-kalos-laverre-stage/KalosAutumnRoutes.rb"=>"3bea796f35efe407afe2907a0f8adec9dbce59443636e378776f1a68ebf9d5ae",
    "Data/blue-mapid-kalos-laverre-stage/KalosBallFactory.rb"=>"791c2f039404158aabb3773fadf3589260427bb44393dfcf29a22d351ccc8281",
    "Data/blue-mapid-kalos-laverre-stage/KalosDendemille.rb"=>"057a1d5954135101d04075f2004ecef3a6597558e3971064a5f9a68dd86da274",
    "Data/blue-mapid-kalos-laverre-stage/KalosLaverreGym.rb"=>"cf0c3615826d507eb5ffaa43aa186f6b66ae8a47738b3de8fe297d7445aeb9bf",
    "Data/blue-mapid-kalos-laverre-stage/KalosLaverreServices.rb"=>"f7b2b7e13a09f35098fa441596a2e2b191f4a4d23e286391e5736ed0972d428e",
    "Data/blue-mapid-kalos-laverre-stage/KalosLostHotel.rb"=>"a97a5e31838a56fb56201be4900fb8acefe768265be3e00ba7f8c5ca4b50a79b",
    "Data/blue-mapid-kalos-laverre-stage/encounters_autumn_x.txt"=>"92f8ee2adb88b6ce16dd60be14668f5d492250cd33f46ef7a39d7abe1aef3d7b",
    "Data/blue-mapid-kalos-laverre-stage/encounters_autumn_y.txt"=>"ea5bab91c8c11cc509b91c033eeb0bbb54cf8984444d949c2a15e231199bdf75",
    "Data/blue-mapid-kalos-laverre-stage/trainer_types_kalos_autumn_routes.txt"=>"2173b76337e0266283dd6f251db2b52b35ee546127a0416fde05c9b04d362f1c",
    "Data/blue-mapid-kalos-laverre-stage/trainer_types_kalos_ball_factory.txt"=>"287731ee1cb899762a6f9d26eea51f3e9d792582d1990b69090385b157cf11cb",
    "Data/blue-mapid-kalos-laverre-stage/trainer_types_kalos_laverre_gym.txt"=>"693d6b5640ab32f4393180298a3e87c8d0eb50c00aa2d2d52046c435064e706f",
    "Data/blue-mapid-kalos-laverre-stage/trainer_types_kalos_lost_hotel.txt"=>"d9a51641cfe019cc61c36be3152d4318ccbce802031d185a395a8b21558b85cc",
    "Data/blue-mapid-kalos-laverre-stage/trainers_kalos_autumn_routes.txt"=>"a1712901b5e7de2e959e3af1ac86bc1246f1411d31cac562b390dd720719e3fb",
    "Data/blue-mapid-kalos-laverre-stage/trainers_kalos_ball_factory.txt"=>"96b6264311351106885854a431770bcf4ede4de09a53dfd7f87626b630134367",
    "Data/blue-mapid-kalos-laverre-stage/trainers_kalos_laverre_gym.txt"=>"0f24b9bafef6e37882c34398c7a5fe517e3af3ba39761dc7df932382bdaf16bc",
    "Data/blue-mapid-kalos-laverre-stage/trainers_kalos_lost_hotel.txt"=>"f92ff94965dfd0a094c9893d8ce0c62976f73425bf1f1aa22ddaa3c65df7636a",
    "Data/blue-mapid-kalos-mountain-dex/KalosMountainDex.rb"=>"7f66e4381a2929eb83452d6465f3be22edb33fb8731d722ddb6d055365dd2edc",
    "Data/blue-mapid-kalos-mountain-dex/KalosMountainDexInstallation.rb"=>"518399fd51f3f5590631ad1587e2f66800dcd4a579d3124baca456b0ac1ec8a3",
    "Data/blue-mapid-kalos-mountain-dex/KalosMountainDexOrder.rb"=>"aa790a179db8e7a228a8858c5f6146b7b7d4383101302376d4063cadc6349db8",
    "Data/blue-mapid-kalos-opening-ecology/encounters_kalos_opening.txt"=>"5469135bf22456af99e36838376bf95157c45b2a89f92b89c2a0679f63291023",
    "Data/blue-mapid-kalos-postgame-stage/KalosAnistarMegaUpgrade.rb"=>"62b2bbdf462228569a585a0002b5d428b6eaf956d08ee252d8d17c77aa461bc6",
    "Data/blue-mapid-kalos-postgame-stage/KalosFriendSafari.rb"=>"d3b6e2f34e95cf272d427eabce94de6eef5ec299a749544431bd7e5c1ac2a548",
    "Data/blue-mapid-kalos-postgame-stage/KalosKiloudeRival.rb"=>"df72159d106df6b97c0e339d764b18f6ca9e3d54c9b60a15e23fc1309e695661",
    "Data/blue-mapid-kalos-postgame-stage/KalosKiloudeTrain.rb"=>"70fbd8fed105f4b1a401d72ed946c180a918b1644e95fbf49fa2d33cfe5ee8d4",
    "Data/blue-mapid-kalos-postgame-stage/KalosLookerFirstCase.rb"=>"cea873b2f1a39dd4f69ea012c439b45846272c4d38bba68d3b1482fe18469bc5",
    "Data/blue-mapid-kalos-postgame-stage/KalosMaisonSingles.rb"=>"09e77ec721c02d7f64c204a64457cf1e52022a1ee97c7e065a3108667d65227a",
    "Data/blue-mapid-kalos-postgame-stage/friend-safari-slots.json"=>"e960829a6271cdac3d6d93be0060713d7be47bd12f354f9854604c8da7a22bb7",
    "Data/blue-mapid-kalos-postgame-stage/items_kalos_tmv.txt"=>"6e68e72b23f3c48d4b0d0668409efb6714069d27d873923f54453c35764ccc29",
    "Data/blue-mapid-kalos-postgame-stage/trainer_types_kalos_postgame.txt"=>"4b57d8208ac019963119e289675a1900e332d4450af4e114582d596645d6623f",
    "Data/blue-mapid-kalos-postgame-stage/trainers_kalos_postgame.txt"=>"f3c14eaec9ee09ad55e0a4c47078d3d64bc7430e417cb9c68a0f39e8024b59ed",
    "Data/blue-mapid-kalos-power-prism-stage/KalosLaverreTrail.rb"=>"45138931a43e8bf9d0a8d3a1257444c98bfbb88a8d8077224374b017c9c0d2c2",
    "Data/blue-mapid-kalos-power-prism-stage/KalosLumioseNorth.rb"=>"b4e0d0202994abd491af92274410b61d155772e5a70a50b666065568fbcaf8c0",
    "Data/blue-mapid-kalos-power-prism-stage/KalosPowerGenerator.rb"=>"d6b762cb5564e7817a97b35416da0c33bdb15089ffa80888cb6ee73eb4d6a6bf",
    "Data/blue-mapid-kalos-power-prism-stage/KalosPrismTower.rb"=>"6eaaec39ed8fdf162920e1fa68aa4a2f6d20c8eeca931d42f5a82394f159958b",
    "Data/blue-mapid-kalos-power-prism-stage/encounters_r14_x.txt"=>"5abd7df163d3e9417635aeef2d9006883d1209a7898e1c4f178b907db4e447ad",
    "Data/blue-mapid-kalos-power-prism-stage/encounters_r14_y.txt"=>"5abd7df163d3e9417635aeef2d9006883d1209a7898e1c4f178b907db4e447ad",
    "Data/blue-mapid-kalos-power-prism-stage/trainer_types_kalos_laverre_trail.txt"=>"0357a8ba0bd64bc102f55eae017eb829611fe5b9b9f74f68517eada0449c3543",
    "Data/blue-mapid-kalos-power-prism-stage/trainer_types_kalos_power_generator.txt"=>"a4ea9e94fbe6342518dc6b818b182b7fcfd29c0ebbaee75437d4699b63ab4b41",
    "Data/blue-mapid-kalos-power-prism-stage/trainer_types_kalos_power_plant.txt"=>"c5f9edb99c265e778fad782e77bc98efca3de719c55fb63632cb4e01638bb64a",
    "Data/blue-mapid-kalos-power-prism-stage/trainer_types_kalos_prism.txt"=>"17f9836244583060d954c1fe6776e5dd74342cd7767733bc3b2894a4df96d62d",
    "Data/blue-mapid-kalos-power-prism-stage/trainers_kalos_laverre_trail.txt"=>"95a10b26721825b96b98b857c68d76403950243cb6bc61f56fb6c93dcdcc151b",
    "Data/blue-mapid-kalos-power-prism-stage/trainers_kalos_power_generator.txt"=>"fc1aadbcdda84504620fb386d5058e345f71ad482bd2229bff5c1718a6ca737b",
    "Data/blue-mapid-kalos-power-prism-stage/trainers_kalos_power_plant.txt"=>"a798daa96297674e6ceeca5ea6d4fe410903196d0a1764a7d1b4dfbe8203e858",
    "Data/blue-mapid-kalos-power-prism-stage/trainers_kalos_prism.txt"=>"7a37b7e5b6feb2f32c52d71613d5abd83f41fbba5c072afbfc6d9baf71c11ffe",
    "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"=>"ec44cc8f4c5d1e002cf23836cbfbf182be7a56eee64c86665d715b91fa40c49e",
    "Data/blue-mapid-kalos-r07-stage/KalosRouteSeven.rb"=>"ce9a74050e74a668058f62563bc699f29f43ef900dabb4b1069a70d8eb6503b8",
    "Data/blue-mapid-kalos-r08-stage/KalosAmbrette.rb"=>"69a30db55d9d0758053999ae4722fec82e4050313d28248422b79fe94f0554b9",
    "Data/blue-mapid-kalos-r08-stage/KalosConnecting.rb"=>"01e35306c54624065578f06c1057578344c127be6275f0ca3be209481f20c78e",
    "Data/blue-mapid-kalos-r08-stage/KalosCyllage.rb"=>"c9052ccdd31654b8662f4ff7b6b9388e4c9796778d82776b7d8e9ff408ef45c3",
    "Data/blue-mapid-kalos-r08-stage/KalosCyllageField.rb"=>"ec4326d1086032bfc9d7b65a391ab64c1dcb49c71064cd2dd1c9fc12ad02ecb8",
    "Data/blue-mapid-kalos-r08-stage/KalosGeosenge.rb"=>"8d20cbaa380715022d8871940702cd712f3f1bfe232ee2c47c33d106c690d5c6",
    "Data/blue-mapid-kalos-r08-stage/KalosGlittering.rb"=>"a98773efb7887238ea6b2f2bc3b04242d78d56a5f5377cf2185cc44cc5c4f9f3",
    "Data/blue-mapid-kalos-r09-stage/KalosRhyhornRide.rb"=>"56e6688f0c77c0f09b37a96e02e272acba424c1688b4dbffdc4454a8f2f58682",
    "Data/blue-mapid-kalos-r12-stage/KalosCoumarineCoast.rb"=>"b9c03fd30fa6ba42f5e7afef73a708317e7240a0b16dc4e6c7d3bc28fb9caaaf",
    "Data/blue-mapid-kalos-r12-stage/KalosRoute12Surf.rb"=>"cb9319afcb66f5b692e213d5ff46d3705fa357817ef901ecd3c3e4569078558e",
    "Data/blue-mapid-kalos-r12-stage/KalosTowerMega.rb"=>"b64c19a4267fc77f7005b07abe459144241575f6aa5465bec54b14c6f734d540",
    "Data/blue-mapid-kalos-r12-stage/encounters_kalos_r12_x.txt"=>"777a39507161089d54bbe2651181902de2d83b831cab2b74ee8a3b646d98341b",
    "Data/blue-mapid-kalos-r12-stage/encounters_kalos_r12_y.txt"=>"fbb5c31f9b5ce15e2cdfb3c1b1cfd0a5f32a09599fbf81b12883015fd69554ce",
    "Data/blue-mapid-kalos-r12-stage/trainer_types_kalos_coumarine_coast.txt"=>"7191b391e6406e64c46596827b613c3c4a1126f11b664651617e423d5aa8e06d",
    "Data/blue-mapid-kalos-r12-stage/trainer_types_kalos_tower_mega.txt"=>"e04e6dc84f6ec2914826639f6f8defb7b6086d28dca483ee0cfce4a183e44384",
    "Data/blue-mapid-kalos-r12-stage/trainers_kalos_coumarine_coast.txt"=>"cf1309f09fb1ddf550795f1443a78ecdde7be75da50c579ed4ffa127aa911243",
    "Data/blue-mapid-kalos-r12-stage/trainers_kalos_tower_mega.txt"=>"9c9e5f5d387e01fa8d46f2b09400975aa94640279e22e6ba1aeddb6f979c75f9",
    "Data/blue-mapid-kalos-r13-stage/KalosFlyBindings.rb"=>"24bdc9aaf49e752881f7a763e4b4980760d03e88acdacbe29ca47aefe2c964db",
    "Data/blue-mapid-kalos-r13-stage/KalosPowerPlant.rb"=>"a5d2de729cce92535541caf331ef48f8e2c959b9f7a7d63c668318f7b3e54749",
    "Data/blue-mapid-kalos-r13-stage/KalosR13Dust.rb"=>"68eb3abc4afda0a1623c5a06990c39e14a791eb894a4fc9fb68ad08a088cb9e3",
    "Data/blue-mapid-kalos-r13-stage/KalosR13DustBindings.rb"=>"96ebfbdd369d122a60d1ff6d4f0663594169d8b80875ec18c6442b4b5dc7f5df",
    "Data/blue-mapid-kalos-r13-stage/KalosRoute13Fly.rb"=>"926a93236023092477d5ff26fb95a1fa7d923f36fe00131c6e5b4a339940f0b9",
    "Data/blue-mapid-kalos-r13-stage/encounters_r13_x.txt"=>"1e00a6331c424b1fef606e2d218aa15ed81a07a10aebf111065e8e1fa523b244",
    "Data/blue-mapid-kalos-r13-stage/encounters_r13_y.txt"=>"1e00a6331c424b1fef606e2d218aa15ed81a07a10aebf111065e8e1fa523b244",
    "Data/blue-mapid-kalos-road-trainers/KalosRoadTrainers.rb"=>"c931a6424e733763ad5721fef750a1e16156dcfae9602c2277247d29da9f6d1d",
    "Data/blue-mapid-kalos-road-trainers/trainer_types_kalos_roads.txt"=>"1246db90b879204cc83eef0344fa5c8eb02155514486f0b9756254d158c6e983",
    "Data/blue-mapid-kalos-road-trainers/trainers_kalos_roads.txt"=>"25d0e998fcc89114bd71c2e064acb0025bb1a71b9f0dda06a4c2fd23463b446c",
    "Data/blue-mapid-kalos-saga-stage/KalosFlareEgress.rb"=>"6b3718c47bde0f5d35fb20b43126760011c061b9bcb33ddbfab96116685d07df",
    "Data/blue-mapid-kalos-saga-stage/KalosFlareFinale.rb"=>"5c8e8a2ca83a3a61f3a83a69f64ca0a11dfd8536f2e74d3eacc9beed7e90def2",
    "Data/blue-mapid-kalos-saga-stage/KalosFlareHQ.rb"=>"213853175c272bce10e2cb7c45ce1fa4412e641722401412d5edf5af5249bf97",
    "Data/blue-mapid-kalos-saga-stage/KalosLeagueDiantha.rb"=>"326271d9174155f00fbb242bee88d1078205565a5e53c090a907d1c9cb2fa209",
    "Data/blue-mapid-kalos-saga-stage/KalosLeagueEntry.rb"=>"16197a458e7768133193fc490d064c87f6eeafe8ce6e901b6df22d8658335d44",
    "Data/blue-mapid-kalos-saga-stage/KalosLeagueHall.rb"=>"9818d0c541b880ce1d68c9de4d744b6e2a1fcec95713265495c9cdf4ff4129be",
    "Data/blue-mapid-kalos-saga-stage/KalosLeagueWings.rb"=>"46a2ceff3b6e4ec2f390e640023d294deee0dcd2cfec7b85f27b20699408618b",
    "Data/blue-mapid-kalos-saga-stage/KalosLumioseCabBindings.rb"=>"9e4c2aa38172e7ef72a6e6c29070bc4767b8c91a76eb46f77a88ac71dd7e565f",
    "Data/blue-mapid-kalos-saga-stage/KalosLysandreEntry.rb"=>"c39c5e7612f617bd7bcd561e3a165dad41a0f50dd1c5ff41b5c780700288f594",
    "Data/blue-mapid-kalos-saga-stage/KalosLysandreWings.rb"=>"e8eb5063c8a86d2aada7080a5fd83e8edc749046486715c4f9a9cbc8d72e7411",
    "Data/blue-mapid-kalos-saga-stage/KalosRiverServices.rb"=>"d7a8f0c88ff2928bdd232b75cb209e9eff335e67e7aa0336cf67b7f82398e7e7",
    "Data/blue-mapid-kalos-saga-stage/KalosSkyBattle.rb"=>"e6ccdae570cd80e692b066a1b588a2d15668f1265976a602dcc30c0980e4a5ed",
    "Data/blue-mapid-kalos-saga-stage/KalosVictoryRoad.rb"=>"3d911bb99980974af67a1de044f59e2a53b9c786173d755e977c61e0630ea739",
    "Data/blue-mapid-kalos-saga-stage/encounters_opening_flowers_x.txt"=>"44a331a19a4718c75a046ed222c6dc638332c3e06ff0a8e38f85cef567c38ec6",
    "Data/blue-mapid-kalos-saga-stage/encounters_opening_flowers_y.txt"=>"5c1c5f487e83cab04e4afe0eb919c02ebe45a5dca1c3a9320c08ef8f855bce64",
    "Data/blue-mapid-kalos-saga-stage/encounters_victory_x.txt"=>"446ccdd1e8303c15719a865a57a5c75861f829ff653585bba576d6f72ddb9e3a",
    "Data/blue-mapid-kalos-saga-stage/encounters_victory_y.txt"=>"446ccdd1e8303c15719a865a57a5c75861f829ff653585bba576d6f72ddb9e3a",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_chateau.txt"=>"38756e86c87cb9af9900eb0f2c13efa55350baf6e6ba0188ccf6c7cd5b1db24e",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_flare_hq.txt"=>"8f312ed746a8efe5f218528576c7d77f0df29507656205383c952584e13c8dcf",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_league_diantha.txt"=>"9e6d99df31dfea5777633842155ad02cd50ba3b78513bc88b0663df5d5f7504b",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_league_entry.txt"=>"dc569a0bf979a5fb01f4cdc499ec013069a67d607cc9ec79476c2708a71af984",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_league_hall.txt"=>"2f425e668c15340bdc2d472d4af0f9af2cf4f6ebc7fe1eed7e5b88b220244f1b",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_league_wings.txt"=>"787d9f81fcd80bc33cbaf72644c5e37f5ed7dc0d6b3a6d3feaaf841b3d4e782f",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_lysandre_entry.txt"=>"38887b8c9156575a10f56171c2a57f9135c8ef2d27d6570ca41a9cc632d6b66f",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_lysandre_wings.txt"=>"8d65a265624c2661a2e960821357fa0d619d9fa703e0940338fec418aadd25a7",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_r07_artists.txt"=>"ba232e1b63fb30d0366a1b94e983ca065aa32a43c8ff49a0d06f0c05396eac68",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_sky.txt"=>"d875facc5b8dfad8482d31ccda2735d71a67117fa61b96a5001850995c58d8cd",
    "Data/blue-mapid-kalos-saga-stage/trainer_types_kalos_victory_road.txt"=>"9c7e241779f4cc8a519744bf822462473a1d41a8c569c447a1fe482e13168b78",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_chateau.txt"=>"baa18ecd413283e66f6e7ccc9e9889c0dd292784b3b01005b90721621c822809",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_flare_hq.txt"=>"576801d0f89a50befb76b04855a1a8b58994e42b3e05b0d139f60a9acbf96378",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_league_diantha.txt"=>"a5c7be7176996d1fdd75c39d46c15ad131e58802cb4a9292ad541708b167b78b",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_league_entry.txt"=>"bb920cb31a7dc08f6133dc57e792d39f01b4784b685f08dcc788d369c82605b6",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_league_hall.txt"=>"fbdf866f04932eab5fe368c0a4360ca03d6995ba4625d7b154312769749bd315",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_league_wings.txt"=>"9b7a8ee1e5b2fe7c3ddf90a5c4992485d9e7641337c1c48ff4374c0e92f18e2f",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_lysandre_entry.txt"=>"06c86d03c36f0c67d533b3021b4cf9fbc8bff7f2e070c7ecb7f7a94ed9739ff4",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_lysandre_wings.txt"=>"0ac624a37cd7601922c18ed3bd05f424c154d719edd8f116fc2139e47dcb7312",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_r07_artists.txt"=>"ee9974f569c76d443398a0ad1fcd391b1aa9527170338c8a682a6e3471239e3c",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_sky.txt"=>"ff999f029bb96afe0466b30fc5c5ad1e1fa3db21caedc359dad84cb66102adc5",
    "Data/blue-mapid-kalos-saga-stage/trainers_kalos_victory_road.txt"=>"29dd54e8c56ad23f8fc92742432456074117110e11bd3b2528726bd4cef19fb1",
    "Data/blue-mapid-kalos-santalune-gym/KalosSantaluneGym.rb"=>"c4e90018ed7441a7cb92dc4e8647711516c519dff046324f1c5b1357b38b64cd",
    "Data/blue-mapid-kalos-santalune-gym/items_kalos_santalune.txt"=>"310b44907c9fdf77e5bda0b2a6739daba8ced285ca31f6759854e39b4e52594a",
    "Data/blue-mapid-kalos-santalune-gym/trainers_kalos_santalune.txt"=>"6caf1299b14c5532afffcb0bdec0de0eeafe91a157a7eb210111d0f195e64a35",
    "Data/blue-mapid-kalos-shalour-stage/KalosReflection.rb"=>"33ca6f6dddfdf6990ff6c8ae8067a689878333cb93b362016c323903656e5e2b",
    "Data/blue-mapid-kalos-shalour-stage/KalosShalourGym.rb"=>"d914888cadbfd65ed23e0bcb04722337faf5b14bc40ef8520073c3b30615a197",
    "Data/blue-mapid-kalos-shalour-stage/KalosShalourTower.rb"=>"c4bf0d00d5eecdc169cf25e5e689b3dd4158d1f4f0dbacc54dd5c052d371635d",
    "Data/blue-mapid-kalos-shalour-stage/encounters_reflection_x.txt"=>"4d33fba88389f7d9ab096facccaaf2d4fc121856f62aac71e4f17dc4db48630f",
    "Data/blue-mapid-kalos-shalour-stage/encounters_reflection_y.txt"=>"4d33fba88389f7d9ab096facccaaf2d4fc121856f62aac71e4f17dc4db48630f",
    "Data/blue-mapid-kalos-shalour-stage/trainer_types_kalos_reflection.txt"=>"cd8af2cda47fa5dfa267d5ce5e12a3d5fe687ede532b87adb7d3ec013422abde",
    "Data/blue-mapid-kalos-shalour-stage/trainer_types_kalos_shalour.txt"=>"2be52960ba98317f3f5ea23db78dae019583499d227d985936503b5f67815e1d",
    "Data/blue-mapid-kalos-shalour-stage/trainer_types_kalos_tower.txt"=>"6206fe25e7cf200d2afa138c5550de9155b08c82149c5099f087c95fffa88b12",
    "Data/blue-mapid-kalos-shalour-stage/trainers_kalos_reflection.txt"=>"f48e55cdddcec4d09fdb3dba69ff9b09e7a96ee7a848d25d52b3209ce87b6064",
    "Data/blue-mapid-kalos-shalour-stage/trainers_kalos_shalour.txt"=>"306ab681833203c7dba90501ff2f0d91de23ecf59e18e0f55d225045d4dc6831",
    "Data/blue-mapid-kalos-shalour-stage/trainers_kalos_tower.txt"=>"3d68238ff00b7202b3de05643380313fe2a959829597735defd07f893a90f4e8",
    "Data/blue-mapid-kalos-skiddo-ranch/KalosSkiddoRanch.rb"=>"df7b7bc15b7a7aa11695506a89a8162b5eaa95cccc7dcd63e2298a433e501a83",
    "Data/blue-mapid-kalos-xy-stage/catalogue.json"=>"c42cbd8f73f118f626a6b603e11d6a53686c56535f38fb6d79b1020e017138a0",
    "Data/blue-mapid-kalos-xy-stage/encounters_x.txt"=>"f6dbce3b887e429b421516ae44172be8d8567d6d0ce92f893e7a26d2d44a221d",
    "Data/blue-mapid-kalos-xy-stage/encounters_y.txt"=>"a31c4176c2873d33bf9b85f379b55fc88afafe07938e448cf719768f9a8ee6c8",
    "Data/map_metadata.dat"=>"8e1851fe57d120c565b0d6c00d63613d21dac6094785d69e5f36e375cd009afd",
    "Graphics/Items/TMVPASS.png"=>"7651a9b3cb0ad6f3f0eada2d2196c7ef12b959eb02a3ec8486715090d4b8888d",
    "Graphics/Tilesets/Kalos_Santalune_Web.png"=>"de1a9e3dd1c28ac76bcfc8679879251cc8bfe7551619c601f4f3676bf3323d67",
    "Graphics/Tilesets/Kalos_XP_Compact_214.png"=>"537bc805ad43ec7d0994cbf8716d4c39a9543c71511a49233e0a1acc31ca99e2",
    "Graphics/Tilesets/Kalos_XP_Compact_215.png"=>"2d42a016660869246000f0512c16e73ab998e99771a1605d246f09422af80657",
    "Graphics/Tilesets/Kalos_XP_Compact_216.png"=>"324f70bd82653edb62e2b435670f00f0105e95957df0a3f4d110517c02aec204",
    "Graphics/Tilesets/Kalos_XP_Compact_219.png"=>"d1288e54f9c2bfc8e4e415eeffb5df7aebf7fac468a2d7d678cde74119effec9",
    "Graphics/Tilesets/Kalos_XP_Compact_220.png"=>"40f403e9d2ed3d3a43c1d3c9ec2bc7231879bb5728dbb3ad481e7cb18f7322e9",
    "Graphics/Tilesets/Kalos_XP_Compact_221.png"=>"fd5c87ed97d17a320c547ad80c480007a662a00cc5e96ed53534d60f862e056d",
    "Graphics/Tilesets/Kalos_XP_Compact_223.png"=>"258f2c5b560c7c6c61b5e99da961a70fb6ee54716030531873b781f832d42a75",
    "Graphics/Tilesets/Kalos_XP_Compact_224.png"=>"468ab7e995da1e13e499341313e1286d6745aacbed97356297365e04200ec33a",
    "Graphics/Tilesets/Kalos_XP_Compact_234.png"=>"3d8b82f87196ff3e2d88f326336b3026e4059038c71509e9e19848ced82d7bfa",
    "Graphics/Tilesets/Kalos_XP_Compact_236.png"=>"a7e924c4c402e3cba927b21f3ade81cca250024ece8d0e9472cfb7f5dcb8a95b",
    "Graphics/Tilesets/Kalos_XP_Compact_237.png"=>"0d43fe84ae8b78167c79b6d11fe0face3dfc64fe760e0e800d718b18766a00bf",
    "Graphics/Tilesets/Kalos_XP_Compact_238.png"=>"52fa263a805df763586b26bc28065f19b32a66939df85e42f7eca8cbef7196ff",
    "Graphics/Tilesets/Kalos_XP_Compact_239.png"=>"7fddb0dcc63ea53f7608e7b3cdf7014edb9ac71e35498b36e1a68ccd9edafb69",
    "Graphics/Tilesets/Kalos_XP_Compact_240.png"=>"27f812bc2d5255e90d3b6ea0e92c65e742228169985c04c9290da33249f3773f",
    "Graphics/Tilesets/Kalos_XP_Compact_241.png"=>"2ef583c0e3171d2e3780ffdec4b56428e5a590751539e2221476d7ab62666279",
    "Graphics/Tilesets/Kalos_XP_Compact_242.png"=>"9b424892b6d575c1b767610ff37cd6539c6856d6aa787eb95714ab9b42bb8123",
    "Graphics/Tilesets/Kalos_XP_Compact_243.png"=>"324dfd1356958814422d602c8347dc3e849357ac14a2c42f9a54e50442b54a65",
    "Graphics/Tilesets/Kalos_XP_Compact_244.png"=>"add9ff98dce1d3eca5b0250d8d14ef839195010c598a88aeca647ac2ca60e91d",
    "Graphics/Tilesets/Kalos_XP_Compact_245.png"=>"b2c3930e83c172801a0a3940915d0809ae26be804e72a01c1c7957e0cdd7c139",
    "Graphics/Tilesets/Kalos_XP_Compact_246.png"=>"025ed3c1ad54ef37b4b0f1e7cf8c40c50a123904659e2f36942bd478b98bf4e8",
    "Graphics/Tilesets/Kalos_XP_Compact_247.png"=>"ee369c8145916d85bcde3990801262eb130d94b4b6a215982d884ad2488efe05",
    "Graphics/Tilesets/Kalos_XP_Compact_248.png"=>"298c29e23da2a40311091fe60a9b30554bdc635a61a559eabbe7d8089a822d89",
    "Graphics/Tilesets/Kalos_XP_Compact_249.png"=>"7e73877103bb59b18ef00db854af712549b9d9481d27409b12dfa6d488e08a2a",
    "Graphics/Tilesets/Kalos_XP_Compact_250.png"=>"a9a044eab2854f62274ce50c24d0ae9db7f7efa7dc9d1142844c3b1a137ee4b8",
    "Graphics/Tilesets/Kalos_XP_Compact_251.png"=>"5e113b0fefd29fc930522dfa59409be46248000fa741d58e8ab9a3ac1ae91d4b",
    "Graphics/Tilesets/Kalos_XP_Compact_252.png"=>"3eb940ef70ade5c7bedc96a9a9f96a3242d2ab25709e03972dc3d5dc6013af60",
    "Graphics/Tilesets/Kalos_XP_Compact_253.png"=>"22d76715cfdc134d7c09fa09183969462380c434ffd79c69be3b12af2277bb56",
    "Graphics/Tilesets/Kalos_XP_Compact_254.png"=>"9214e6812dcd9d7d87129971c8ff0c63935921aa50347382494ff49c1b430b63",
    "Graphics/Tilesets/Kalos_XP_Compact_255.png"=>"b87de13033d64e304a369f4b06091c140c88704153208dbdd87b18dab14fa576",
    "Graphics/Tilesets/Kalos_XP_Compact_256.png"=>"37dc1c4278a3ec37782b98455c636976536a0e9c3d4f435e9eae573c666c69bb",
    "Graphics/Tilesets/QA_Kalos_R04_Wild.png"=>"7f40cf96cfb5450d165b01d5c44609d22bd95c905b8ea7e6fefc220dd7d7e065",
    "Graphics/Tilesets/QA_Kalos_R06_5022.png"=>"1e99ae46b90d77fb1d17084bf9a29aacb0cb1207b7f5e93b26ef9b3cb32c5220",
    "Graphics/Tilesets/QA_Kalos_R06_5106.png"=>"06fdfe8283a9eacbe9698a6ec69086bfac0c1f47b245105273f40720acd9a219",
    "Graphics/Tilesets/QA_Kalos_R06_5111.png"=>"9b424892b6d575c1b767610ff37cd6539c6856d6aa787eb95714ab9b42bb8123",
    "Graphics/Tilesets/QA_Kalos_R06_5112.png"=>"c2265908b1f8eacb5db54e8bd3c2c81ffe85813ca27f4cbc0c525abf6fd69d92",
    "Graphics/Tilesets/QA_Kalos_R06_5139.png"=>"d6f465f4b5a1df1c1241603bf30c1e2fc205bdb9fe46f4393c04639a73dbaa62",
    "Graphics/Tilesets/QA_Kalos_R07_5112.png"=>"c2265908b1f8eacb5db54e8bd3c2c81ffe85813ca27f4cbc0c525abf6fd69d92",
    "Graphics/Tilesets/QA_Kalos_R07_5113.png"=>"a1957155a7d872a257b062bb81a202b36cb6863928b8ac515b4c142fe31d7c71",
    "Graphics/Tilesets/QA_Kalos_R07_Wild.png"=>"c438786b77c5138004b7b130bd1a1daa2959de95187d447728199328314072fa",
    "Graphics/Tilesets/QA_Kalos_R08_R07W_Cave.png"=>"aa5f03e075bbce7bd25fd9b9fda9fbadc568e6942c550f07049003f7a269a851",
    "Graphics/Tilesets/QA_Kalos_R08_V2.png"=>"a2622330e758f78a862e88b6b17a517bb8358ab257a7b2f073b2e6384d4def0b",
    "Graphics/Tilesets/QA_Kalos_R09_V1.png"=>"4b74c922a79dd6f85a72362a32160d77417a80c1ae853f1a40ca5a3b7f202233",
    "Graphics/Tilesets/QA_Kalos_R10_V1.png"=>"bba0fe3401b56f1b39f14b98e6509b02c006eb18dc2020086515526d24835e4e",
    "Graphics/Tilesets/QA_Kalos_R11_V1.png"=>"40e2060fa9cb86c00beeef2c5644a7bc5bd4859b873d1bd36342bda64604f85a",
    "Graphics/Tilesets/QA_Kalos_R12_Surf.png"=>"f82df265f8c40478d7f41b89aa9211b7cefb3646757f8e43ecf8bcb07edcae20",
    "Graphics/Tilesets/QA_Kalos_R13_V1.png"=>"7b8a447d93edeb3419437a9b59843d03abea9bd5e3a3316f6539876949340110",
    "Graphics/Tilesets/QA_Kalos_R14_V1.png"=>"58286a9f0a2445e875c550ee54c2af3bb606d7cb7e4ddf56ad1c9032a3650c44",
    "Graphics/Tilesets/QA_Kalos_R15_V1.png"=>"4fe6be0ddc1eccb9348569e298d08d2c3485629e0a630a1022b59fdbc4c9b23f",
    "Graphics/Tilesets/QA_Kalos_R16_V1.png"=>"8bb9ac6497e89ea0ac84e0982b7e4718248c7332c7c5d13ba4755990411a68a7",
    "Graphics/Tilesets/QA_Kalos_R17_Mamoswine.png"=>"6b4f3c71b96c83848d888f37d02537c7ed4863fac3ba9a4d8e5458d8dc513966",
    "Graphics/Tilesets/QA_Kalos_R18_V1.png"=>"0dfb5580c06ca57e190d5f02eda50a419e59333e80e41a68ded1c02df4699a7d",
    "Graphics/Tilesets/QA_Kalos_R19_V1.png"=>"257e863ba48f3a79693b798ff6da80375215c89dc8173186937b54ae534576b7",
    "Graphics/Tilesets/QA_Kalos_R21_V1.png"=>"f729105c61dcc909420ff0cbbd91c7ca52e4d90d24eef148ab1e793b38a54fe9",
    "Graphics/Tilesets/QA_Kalos_R22_V1.png"=>"d79c729f568fc0f9122c97e454965158f2c18495d710ef4d3cea67c4058a78a7",
    "Graphics/Tilesets/QA_Kalos_Village_Grass.png"=>"bee4975080c76e053d1e0285649f48c7631a64f040efd774c29f765d9c10e625",
    "Graphics/Tilesets/QA_Kalos_Winding_Woods_Grass.png"=>"bee4975080c76e053d1e0285649f48c7631a64f040efd774c29f765d9c10e625",
    "Graphics/Tilesets/QA_Kalos_XY_R05.png"=>"426692b18cae0770d757f0b9708e5f553007a8a0f69cb75bb9f18add1adb784c",
    "Graphics/Tilesets/QA_Kalos_XY_R06.png"=>"0d20ce34363717b7fbf507aadb1199ed7a4a9e990f3f70935accaac05abfb782",
    "Graphics/Trainers/BLUE_KALOS_ANISTAR_PSYCHIC.png"=>"96b6b1f8719996e1777b02799d6399ee7fbb4f53710ff8b701e7b9fdb0b31027",
    "Graphics/Trainers/BLUE_KALOS_ARTIST_DUO.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ARTIST_F.png"=>"d8a88f3561c580e66b5bcbf30e7b79013371c2e6745b2a77e6cbf718f313b48f",
    "Graphics/Trainers/BLUE_KALOS_ARTIST_M.png"=>"e799ae6f1abcda543d9c185cac7cdb1dff6ae382855d1b7914cc9798e33fcd61",
    "Graphics/Trainers/BLUE_KALOS_AUTUMN_RANGER.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_AUTUMN_WALKER.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_AZURE_FISHERMAN.png"=>"1d27982c99fb62914788b1d847723d28f66e1eebd0f4bd252c9c016e5327f4f0",
    "Graphics/Trainers/BLUE_KALOS_CHAMPION_DIANTHA.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_CHATEAU_MAN.png"=>"e799ae6f1abcda543d9c185cac7cdb1dff6ae382855d1b7914cc9798e33fcd61",
    "Graphics/Trainers/BLUE_KALOS_CHATEAU_WOMAN.png"=>"d8a88f3561c580e66b5bcbf30e7b79013371c2e6745b2a77e6cbf718f313b48f",
    "Graphics/Trainers/BLUE_KALOS_COUMARINE_RANGER_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_COUMARINE_RANGER_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_COUMARINE_RIVAL_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_COUMARINE_RIVAL_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_CYLLAGE_ACE_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_CYLLAGE_ACE_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_CYLLAGE_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_E4_DRASNA.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_E4_MALVA.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_E4_SIEBOLD.png"=>"e799ae6f1abcda543d9c185cac7cdb1dff6ae382855d1b7914cc9798e33fcd61",
    "Graphics/Trainers/BLUE_KALOS_E4_WIKSTROM.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_EPILOGUE_AZ.png"=>"e799ae6f1abcda543d9c185cac7cdb1dff6ae382855d1b7914cc9798e33fcd61",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_ADMIN.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_ALLY_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_ALLY_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_GRUNT_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_GRUNT_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_FACTORY_SCIENTIST.png"=>"d378bc7ca2d6d342b795d24d8a94dd6a548e9ba84305d4645b7c9457f94d7b5c",
    "Graphics/Trainers/BLUE_KALOS_FLARE_XEROSIC.png"=>"d378bc7ca2d6d342b795d24d8a94dd6a548e9ba84305d4645b7c9457f94d7b5c",
    "Graphics/Trainers/BLUE_KALOS_FROST_GRUNT.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_FROST_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_FROST_MABLE.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_GLITTERING_CA.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_GLITTERING_FLARE.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_GLITTERING_FLARE_F.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_GLITTERING_SE.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_GRANT.png"=>"811b5a3e4f10349aa1c8e670356a7fc185d859ad60ec520a679a394ec1719447",
    "Graphics/Trainers/BLUE_KALOS_HOTEL_PUNK_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_HOTEL_PUNK_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_HQ_ADMIN.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_HQ_BOSS.png"=>"bda6ea1efa580a95314fc901052a90a3619f11def335b6395c7ade2c6986dc23",
    "Graphics/Trainers/BLUE_KALOS_HQ_SENTRY.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_KILOUDE_RIVAL_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_KILOUDE_RIVAL_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_KORRINA_ROUTE.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_LAB_SCIENTIST.png"=>"d378bc7ca2d6d342b795d24d8a94dd6a548e9ba84305d4645b7c9457f94d7b5c",
    "Graphics/Trainers/BLUE_KALOS_LAVERRE_FURISODE.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_LYSANDRE_BOSS.png"=>"bda6ea1efa580a95314fc901052a90a3619f11def335b6395c7ade2c6986dc23",
    "Graphics/Trainers/BLUE_KALOS_LYSANDRE_STAFF_F.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_LYSANDRE_STAFF_M.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_MAISON_LASS.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_OLYMPIA_LEADER.png"=>"d00006caec6a64f8dad5ebfb053f01574c5237e6283fe29562b8709b8b624a10",
    "Graphics/Trainers/BLUE_KALOS_OPENING_TRAINER.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_POWER_ADMIN.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_POWER_ALIANA.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_POWER_FLARE_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_POWER_FLARE_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_POWER_GEN_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_POWER_GEN_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_PRISM_ACE.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_PRISM_FAN.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_PRISM_LEADER.png"=>"fe500ea95bf46f6eb9d2c285f83047dc2e5aeb91ede16359f2b6342e9c38092a",
    "Graphics/Trainers/BLUE_KALOS_PRISM_STAR.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_PRISM_STUDENT.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_R10_FLARE_F.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_R10_FLARE_M.png"=>"d7fdc77d58f562bc2fb3fc46b69e4517053acd31a9f5d7deaa41c794889dbafd",
    "Graphics/Trainers/BLUE_KALOS_R11_BRAINS_BRAWN.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R11_FIGHTER.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_R11_PSYCHIC.png"=>"96b6b1f8719996e1777b02799d6399ee7fbb4f53710ff8b701e7b9fdb0b31027",
    "Graphics/Trainers/BLUE_KALOS_R12_BREEDER_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R12_BREEDER_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R12_FISHERMAN.png"=>"1d27982c99fb62914788b1d847723d28f66e1eebd0f4bd252c9c016e5327f4f0",
    "Graphics/Trainers/BLUE_KALOS_R12_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_R12_SWIMMER.png"=>"f4efb836845f5e0562018486c6a5eb65859a24477adb15c1aca9a07fd77c38ec",
    "Graphics/Trainers/BLUE_KALOS_R12_YOUNGSTER.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_R14_FAIRY_GIRL.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_R14_HEX.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R14_RANGER.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R14_RANGER_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R14_RIVAL_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R14_RIVAL_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R18_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_R18_WALKER.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R19_FRIEND_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R19_FRIEND_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_R19_RANGER.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_RAMOS_LEADER.png"=>"e799ae6f1abcda543d9c185cac7cdb1dff6ae382855d1b7914cc9798e33fcd61",
    "Graphics/Trainers/BLUE_KALOS_REFLECT_ACE.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_REFLECT_BELT.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_REFLECT_FIGHTER.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_REFLECT_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_ROAD_ACE.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_BEAUTY.png"=>"d8a88f3561c580e66b5bcbf30e7b79013371c2e6745b2a77e6cbf718f313b48f",
    "Graphics/Trainers/BLUE_KALOS_ROAD_BELT.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_ROAD_FAMILY.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_FANF.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_FANM.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_FISHERMAN.png"=>"1d27982c99fb62914788b1d847723d28f66e1eebd0f4bd252c9c016e5327f4f0",
    "Graphics/Trainers/BLUE_KALOS_ROAD_FRIEND.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_GARDENER.png"=>"7a86c51da7a799b58adbafa038f82a32c2edb9c106bd09fa928334e05a838f5b",
    "Graphics/Trainers/BLUE_KALOS_ROAD_HIKER.png"=>"04c13f7bcffb9dcd6a927aa71a2b6d8ec615de50ee92fa3884b5ec8d70027d76",
    "Graphics/Trainers/BLUE_KALOS_ROAD_PRESCHOOLF.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_ROAD_PRESCHOOLM.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_ROAD_PSYCHIC.png"=>"96b6b1f8719996e1777b02799d6399ee7fbb4f53710ff8b701e7b9fdb0b31027",
    "Graphics/Trainers/BLUE_KALOS_ROAD_SKATERF.png"=>"702ea01d8b1e84c97464083c34e5f7e4044932aa4365a9279b3b3f28a15d7caf",
    "Graphics/Trainers/BLUE_KALOS_ROAD_SKATERM.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_ROAD_TOURIST.png"=>"d8a88f3561c580e66b5bcbf30e7b79013371c2e6745b2a77e6cbf718f313b48f",
    "Graphics/Trainers/BLUE_KALOS_ROAD_TWINS.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_ROAD_YOUNGSTER.png"=>"8c166794e6325bdf1207a13ddaaa5920f33bcd09692536e24edd0c1ea50aecc9",
    "Graphics/Trainers/BLUE_KALOS_SHALOUR_LEADER.png"=>"2abff28d222c54774b762e5f29c4b80676fba02ff5c5f0250bb7789c60f4cb87",
    "Graphics/Trainers/BLUE_KALOS_SHALOUR_SKATER_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_SHALOUR_SKATER_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_SKY_TRAINER_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_SKY_TRAINER_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_SNOWBELLE_ACE_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_SNOWBELLE_ACE_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_TOWER_RIVAL_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_TOWER_RIVAL_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_TOWER_SUCCESSOR.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VALERIE_LEADER.png"=>"c578e106766876b914ecec66257c9b70ebefd8773114422d132c69505a4eb2d8",
    "Graphics/Trainers/BLUE_KALOS_VICTORY_ACE_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VICTORY_ACE_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VICTORY_GATE.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VICTORY_RIVAL_F.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VICTORY_RIVAL_M.png"=>"cf90eb708c9c722f081750d1cce90d13b5a1d5e30e52e538cd3f489d2110553c",
    "Graphics/Trainers/BLUE_KALOS_VIOLA.png"=>"5b5df1635ffd49b9c4a6229c4bfb25463e9d835cd9711767394a6e1c2d6eb057",
    "Graphics/Trainers/BLUE_KALOS_WULFRIC_LEADER.png"=>"d378bc7ca2d6d342b795d24d8a94dd6a548e9ba84305d4645b7c9457f94d7b5c",
    "PBS/map_metadata_kalos_opening.txt"=>"d834c6b58d0eeff2a340b74540dac3344c2da25254dd339b8dc9f463f21ab1f4",
  }.freeze

  def self.r06_walk?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?
  end

  def self.safe_file?(path)
    # All supported paths are fixed relative names, not user data or save paths.
    cursor = BlueKalosAndroidBoot::ROOT
    path.split("/").each do |part|
      cursor = File.join(cursor, part)
      return false if File.symlink?(cursor)
    end
    File.file?(path)
  end

  module NativeDigest
    def self.sha256(bytes)
      Digest::SHA256.hexdigest(bytes)
    end
  end
  def self.crypto
    if !defined?(@android_native_digest)
      @android_native_digest = false
      begin
        require "digest"
        if NativeDigest.sha256("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
          @android_native_digest = true
        end
      rescue LoadError, StandardError
      end
      File.binwrite("Data/kalos-android-digest-mode.txt",@android_native_digest ? "native" : "pure")
    end
    return NativeDigest if @android_native_digest
    # Existing authenticated Windows Hoenn seal has a reviewed pure Ruby SHA
    # implementation; the embedded MKXP runtime need not supply digest gems.
    return nil unless defined?(BlueMapIDHoennReleaseDigests) &&
      BlueMapIDHoennReleaseDigests.respond_to?(:self_test!) &&
      BlueMapIDHoennReleaseDigests.self_test!
    BlueMapIDHoennReleaseDigests
  end

  def self.exact_trainer?
    return false unless defined?(GameData::Trainer) && defined?(GameData::TrainerType)
    type = GameData::TrainerType.try_get(:BLUE_KALOS_VIOLA)
    record = GameData::Trainer.try_get(:BLUE_KALOS_VIOLA,"Viola",0)
    return false unless type && record
    professor=GameData::Trainer.try_get(:BLUE_KALOS_SYCAMORE,"Sycamore",0)
    return false unless professor && professor.pokemon.map { |row| row.values_at(:species,:level) }==[[:BULBASAUR,10],[:CHARMANDER,10],[:SQUIRTLE,10]]
    record.pokemon.map { |row| row.values_at(:species,:level,:moves) }==[
      [:SURSKIT,10,[:QUICKATTACK,:BUBBLE,:WATERSPORT]],
      [:VIVILLON,12,[:HARDEN,:INFESTATION,:TACKLE]]
    ]
  end

  def self.read_authenticated_files(expected)
    h=crypto
    return nil unless h && expected.is_a?(String) && (/\A[0-9a-f]{64}\z/ =~ expected) &&
      ready_files? && safe_file?(MANIFEST) && File.size(MANIFEST)<(r06_walk? ? 66506 : 3500)
    bytes=File.binread(MANIFEST)
    return nil unless h.sha256(bytes)==expected
    lines=bytes.split("\n",-1)
    return nil unless lines.shift==TAG && lines.shift=="legacy_doors=20" &&
                      lines.shift=="map_count=996" && lines.pop==""
    files=lines.map { |line| line.split("=",2) }
    required=r06_walk? ? (REQUIRED|R06_PACKET.keys).sort : REQUIRED
    expected_hashes=r06_walk? ? EXPECTED.merge(R06_PACKET) : EXPECTED
    return nil unless files.map(&:first)==required
    by_name=files.to_h
    return nil unless expected_hashes.all? { |file, d| by_name[file]==d }
    image={}
    files.each do |file,d|
      return nil unless d && (/\A[0-9a-f]{64}\z/ =~ d) && safe_file?(file)
      raw=File.binread(file)
      return nil unless h.sha256(raw)==d
      image[file.freeze]=raw.freeze
    end
    return nil unless exact_trainer? && defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.ready?
    [expected.dup.freeze,bytes.freeze,image.freeze].freeze
  rescue StandardError, LoadError
    nil
  end

  def self.ready_files?
    !File.exist?("Data/blue-compile-request.txt") &&
      safe_file?("Data/blue-kalos-post-viola-ready.txt") && BlueKalosPostViola.ready?
  end

  # The first native bind hashes every byte. Every later query rereads the
  # same files and compares exact binary strings; there are no timestamp,
  # length or sampling shortcuts. The frozen baseline never leaves memory.
  def self.verified_manifest?(expected)
    snap=@authenticated_image
    snap && expected==snap[0] && ready_files? && safe_file?(MANIFEST) &&
      File.binread(MANIFEST)==snap[1] &&
      snap[2].all? { |file, raw| safe_file?(file) && File.binread(file)==raw } &&
      exact_trainer? && defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.ready?
  rescue StandardError, LoadError
    false
  end

  def self.actor_path?
    index=load_data("Data/MapInfos.rxdata")
    return false unless index.is_a?(Hash) && index.size==996 &&
                        (CHAIN+[5022,5071,5099,5109,5110]).all? { |id| index.key?(id) }
    story = {5001=>[101,"KALOS_MOTHER",5,3,"BlueKalosOpening.mother"],
             5004=>[101,"KALOS_PLAZA_STARTER",28,122,"BlueKalosOpening.aquacorde_plaza"],
             5010=>[211,"KALOS_VIOLA",11,2,"BlueKalosOpeningBattle.viola"],
             5071=>[302,"KALOS_PROF_SYCAMORE",10,3,"BlueKalosPostViola.sycamore"]}
    return false unless story.all? { |mid,(id,name,x,y,call)|
      event=load_data("Data/Map#{mid}.rxdata").events[id]
      event && [event.id,event.name,event.x,event.y]==[id,name,x,y] &&
        event.pages.size==1 && event.pages[0].trigger==0 &&
        event.pages[0].list.map { |c| [c.code,c.parameters] }==[[355,[call]],[0,[]]]
    }
    start=load_data("Data/Map5000.rxdata")
    return false unless start.width==9 && start.height==6 &&
                        start.events.values.none? { |e| [e.x,e.y]==[2,1] }
    gate=load_data("Data/Map5008.rxdata").events[4]
    gate && gate.pages.size==1 && gate.pages[0].trigger==1 &&
      gate.pages[0].list[0].code==111 &&
      gate.pages[0].list[0].parameters==[12,"BlueKalosPostViola.r04_open?"] &&
      gate.pages[0].list[1].code==201 &&
      gate.pages[0].list[1].parameters==[0,5109,15,54,8,0]
  rescue StandardError
    false
  end

  # The only intended caller is the separately pinned native QA compiler.
  # A failed seal must not register any availability or alter saved metadata.
  def self.bind!(receipt_sha256)
    @receipt_sha256=@authenticated_image=nil
    image=read_authenticated_files(receipt_sha256)
    return false unless image && actor_path? &&
                        defined?(BlueKalosOpening) && defined?(BlueKalosPostViola)
    BlueKalosOpening.singleton_class.prepend(PhysicalEvents) unless
      BlueKalosOpening.singleton_class.ancestors.include?(PhysicalEvents)
    @authenticated_image=image
    @receipt_sha256=image[0]
    true
  end

  def self.verified_spawn
    return nil unless @receipt_sha256 && verified_manifest?(@receipt_sha256) && actor_path?
    SPAWN
  end

  module PhysicalEvents
    def choose_starter(status)
      # Existing old saves and visiting parties continue to use their old
      # behavior. No save loader may synthesize a fresh starter receipt.
      regions = BlueKalosOpening.regional_state
      return super unless regions && regions["mapid_physical_prologue"].is_a?(Hash) &&
                                    regions["mapid_physical_prologue"]["region"]=="KALOS"
      pending = BlueMapIDLabRegionalStart.prologue_pending?("KALOS")
      return false unless pending && BlueMapIDKalosStartSeal.verified_spawn &&
                          defined?($game_map) && $game_map && $game_map.map_id==5004
      result=super
      if result && !BlueMapIDLabRegionalStart.record_prologue_starter!("KALOS",$player.party.first)
        raise "Recibo do parceiro de Aquacorde divergente; não grave essa partida de teste."
      end
      result
    end

    def mother
      result=super
      regions=BlueKalosOpening.regional_state
      local=BlueKalosOpening.flags
      if result && regions && local && local["letter_delivered"]==true &&
          defined?($game_map) && $game_map && $game_map.map_id==5001 &&
          BlueMapIDLabRegionalStart.prologue_in_progress?("KALOS")
        BlueMapIDLabRegionalStart.finish_prologue!("KALOS")
      end
      result
    end
  end
end
