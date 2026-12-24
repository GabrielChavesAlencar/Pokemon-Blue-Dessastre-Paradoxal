# frozen_string_literal: true
# REVISION 1 R67: 977 floor cells; protects pickups 219445 and 220273.
# ARCHIVE QA CANDIDATE. Loading as source installs no hooks, edits no map and arms nothing.
# No encounters, trainer state, item state, scripts, events, graphics or saves touched.
# Target scope: Paldea offline QA clone only, after the previous final Atlas pass.

module PaldeaUrbanNaturalGroundAtlasQARev1
  # Provenance, not a claim this is a newly applied Android boot.
  REFERENCE_BOOT = "21154ffffbe39a4e39d00facc3766ca488f2def975afe5726bcda3bdea08765f"
  REFERENCE_ATLAS = "51edc9d9bb22b0329a644a897cd765c1ecc281e8a7111529b7981df3a50ce648"
  OLD = [384,0,0].freeze
  NEW = [385,0,0].freeze
  FOUNDATION = ["Data/blue-paldea-integrated-qa/Mapas.rb","Data/blue-paldea-opening/Raster.rb","Data/blue-paldea-opening/NativePort.rb","Data/blue-paldea-opening/DonorTilesets.rxdata"].freeze
  PINS = {
    "Data/blue-paldea-campaign-android/Map8005.rxdata"=>"8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201",
    "Data/blue-paldea-campaign-android/Map8008.rxdata"=>"51c7f7ccda470a39f7e3f557f2df84dffeb9ae1a5010713ac3c4fab3f6b8bc00",
    "Data/blue-paldea-campaign-android/Map8009.rxdata"=>"bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521",
    "Data/blue-paldea-campaign-android/Map8010.rxdata"=>"e108d9ca90050cbba4bacf3b1289db8c49cc25994c30cb0a00f5555ff5ac8cef",
    "Data/blue-paldea-campaign-android/Map8011.rxdata"=>"d3a122b62c8cc9bfecdf35ea3f56183117d63f87647c103cc0df3a6612ce3f22",
    "Data/blue-paldea-campaign-android/Role8005.rxdata"=>"54932afa32a4af3018c93e03b09a5b98f2557e7445eebcf41b8ed09a1b1aa09c",
    "Data/blue-paldea-campaign-android/Role8008.rxdata"=>"72ee77d28181aa81acf790b47ca8e4d39960d32e9e0c3e358d4b9bfbbbfcb698",
    "Data/blue-paldea-campaign-android/Role8009.rxdata"=>"5a2f2c584c50938026eb415ea09a3b9ad2e10c2e19a0c5f887dd3649788510e5",
    "Data/blue-paldea-campaign-android/Role8010.rxdata"=>"b6995123a2a6945500cdadf4733bc335cc28f5c55b233ba098ab26609c66bf97",
    "Data/blue-paldea-campaign-android/Role8011.rxdata"=>"56f4baea5abfa8a638785733f20938b8b3a9e66c36e1355f40cc4589eff94362",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasEightMapsFromFinalPdfQA.rb"=>"7c6fcb292f09dc68d7434d3ae512155d2ea8ab8db14f72fd81193fe3672b6add",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"=>"e295ceca0d3a7bc079693af2b665cc1e10411e774781cc028070b6bcecef2698",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP03Map8001CentroQA.rb"=>"0805a441cf071873d84cda7f4c248a2a4c8ebed2f464fcafbe917655eb96239e",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP03Map8001QA.rb"=>"46730d3a0c543e30e90b6ce22e3d2bdec20d3c174bfa7cb4a096efd130abc499",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroCopaQA.rb"=>"1fc394c4dc60fd4524a8abbe27b9ea66a9b8ded2147d38fa52d48efdcc08cd13",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroFinoQA.rb"=>"7f0468e7c010e7fd934333a3b1e21802c10b659cc21706611a396401df768215",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008QA.rb"=>"51f93a6f8b4f63c2c1da7102f9772162a386d7c70e69aecf39d0c185b652e262",
    "Data/blue-paldea-integrated-qa/PaldeaAtlasSixMapsFromFinalPdfQA.rb"=>"0d949be46c3fed1cceea89daf3d9ab63af394400df72632322b35d51051c6fc2",
    "Data/blue-paldea-opening/DonorTilesets.rxdata"=>"1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5",
    "Data/blue-paldea-opening/Map8000.rxdata"=>"c45b063670128ed084d041bc810d8ad46ce7ea296b18b88399557fa4973b8aff",
    "Data/blue-paldea-opening/Map8001.rxdata"=>"8fe17f6b782446e4a94c8e4faeb7c1d6bfd032f73ccc0ab6657b9c7c6ce740fe",
    "Data/blue-paldea-opening/Map8002.rxdata"=>"cf67d884af2f1102ccc9aae296289b20d093a219c243b64c3b28613560bf6f10",
    "Data/blue-paldea-opening/Map8003.rxdata"=>"260f5fd084a4bcbc79984ff45af2a466f9cfad198e9b2b4dc4622dc5e4806748",
    "Data/blue-paldea-opening/Map8004.rxdata"=>"0813cd7cd61418c80f7773e5cc9dadc03854d7c1cfc4b749af507dc0bf16bb45",
    "Data/blue-paldea-opening/Map8006.rxdata"=>"83cb7a3bca5583b9d604db97ed02015f68380b010c2759cdac76c4ada415c7e4",
    "Data/blue-paldea-opening/Map8007.rxdata"=>"3484d0db2956a9a5bb94d9ff04ce0982e7126f6df0815cad0c545dda34131a4f",
    "Data/blue-paldea-opening/NativePort.rb"=>"c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc",
    "Data/blue-paldea-opening/Raster.rb"=>"97476d38a3eec9616bcc77a9c3518d2eb948246ab8b659789bf0c130dc9d439a",
  }.freeze
  ROWS = {
    8000=>[72,36,[[2,7,7],[3,7,7],[4,7,7]],[[[7,2],[6,2]],[[7,3],[6,3]],[[7,4],[6,4]]],["Data/blue-paldea-opening/Map8000.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasEightMapsFromFinalPdfQA.rb"]],
    8001=>[50,38,[[1,10,10],[34,27,27]],[[[10,1],[9,1]],[[27,34],[26,34]]],["Data/blue-paldea-opening/Map8001.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP03Map8001QA.rb","Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP03Map8001CentroQA.rb"]],
    8002=>[100,89,[[1,15,35],[2,16,32],[3,16,31],[4,16,18],[4,22,31],[5,14,18],[5,23,32],[6,14,18],[6,23,31],[7,14,18],[7,22,30],[8,15,29],[9,15,28],[10,16,23],[10,25,27],[11,16,22],[11,25,25],[12,17,22],[13,17,22],[14,18,19],[14,22,23],[15,18,18],[15,23,23],[69,95,95],[70,95,95],[72,96,96],[73,96,96],[76,3,3],[76,89,89],[77,93,93],[78,2,2],[78,93,93],[79,93,93],[80,87,87],[80,89,89],[80,93,93],[81,2,2],[81,86,86],[81,89,89],[82,86,86],[82,89,89]],[[[28,9],[28,10]],[[26,10],[26,11]],[[27,10],[28,10]],[[25,11],[26,11]],[[23,14],[24,14]],[[23,15],[24,15]],[[95,69],[96,69]],[[95,70],[96,70]],[[96,72],[97,72]],[[96,73],[97,73]],[[3,76],[4,76]],[[89,76],[88,76]],[[93,77],[92,77]],[[2,78],[1,78]],[[93,78],[92,78]],[[93,79],[94,79]],[[87,80],[86,80]],[[93,80],[94,80]],[[2,81],[1,81]],[[86,81],[85,81]],[[89,81],[90,81]],[[86,82],[85,82]],[[89,82],[90,82]]],["Data/blue-paldea-opening/Map8002.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasEightMapsFromFinalPdfQA.rb"]],
    8003=>[110,50,[[1,4,4],[1,68,68],[2,68,68],[3,5,5],[3,10,10],[3,68,68],[4,5,5],[4,10,10],[4,18,18],[4,36,36],[4,38,38],[4,68,68],[5,4,4],[5,39,39],[5,68,68],[6,14,14],[6,17,17],[6,39,39],[6,68,68],[7,27,27],[7,34,34],[7,68,68],[8,21,21],[8,64,64],[8,68,68],[9,21,21],[9,68,68],[10,21,21],[10,68,68],[11,68,68],[12,68,68],[13,67,68],[14,22,22],[14,67,68],[15,64,64],[15,66,66],[15,68,68],[16,68,68],[17,61,61],[17,68,68],[18,68,68],[19,65,65],[19,68,68],[30,8,8],[30,10,10],[34,68,68],[35,68,68],[36,68,68],[37,68,68],[38,67,68],[39,60,60],[39,62,62],[39,68,68],[41,59,59],[41,63,63],[42,63,63],[42,66,68],[43,68,68],[44,68,68],[45,68,68],[46,60,60],[46,68,68],[47,60,60],[47,68,68],[48,60,60],[48,68,68]],[[[4,1],[5,1]],[[68,1],[67,1]],[[68,2],[67,2]],[[5,3],[6,3]],[[10,3],[9,3]],[[68,3],[67,3]],[[5,4],[6,4]],[[10,4],[9,4]],[[18,4],[17,4]],[[36,4],[35,4]],[[38,4],[39,4]],[[68,4],[67,4]],[[4,5],[5,5]],[[39,5],[40,5]],[[68,5],[67,5]],[[14,6],[13,6]],[[17,6],[17,5]],[[39,6],[40,6]],[[68,6],[67,6]],[[27,7],[28,7]],[[34,7],[35,7]],[[21,8],[22,8]],[[64,8],[65,8]],[[21,9],[22,9]],[[21,10],[22,10]],[[68,11],[67,11]],[[68,12],[67,12]],[[67,13],[67,12]],[[22,14],[23,14]],[[67,14],[67,15]],[[64,15],[63,15]],[[66,15],[67,15]],[[68,15],[67,15]],[[68,16],[67,16]],[[61,17],[62,17]],[[68,17],[67,17]],[[68,18],[67,18]],[[65,19],[66,19]],[[68,19],[67,19]],[[8,30],[7,30]],[[10,30],[11,30]],[[68,35],[67,35]],[[68,36],[67,36]],[[68,37],[67,37]],[[67,38],[67,37]],[[60,39],[59,39]],[[62,39],[63,39]],[[59,41],[59,40]],[[63,41],[64,41]],[[63,42],[64,42]],[[66,42],[65,42]],[[67,42],[67,43]],[[68,43],[67,43]],[[68,44],[67,44]],[[68,45],[67,45]],[[60,46],[61,46]],[[68,46],[67,46]],[[60,47],[61,47]],[[68,47],[67,47]],[[60,48],[61,48]],[[68,48],[67,48]]],["Data/blue-paldea-opening/Map8003.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8004=>[104,64,[[45,8,9],[46,9,9],[56,8,8],[56,37,37]],[[[9,45],[10,45]],[[8,56],[9,56]],[[37,56],[36,56]]],["Data/blue-paldea-opening/Map8004.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8005=>[133,94,[[10,83,83],[46,3,3],[67,3,3],[68,3,3]],[[[83,10],[84,10]],[[3,46],[2,46]],[[3,67],[4,67]],[[3,68],[4,68]]],["Data/blue-paldea-campaign-android/Map8005.rxdata","Data/blue-paldea-campaign-android/Role8005.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8006=>[105,74,[[6,40,40],[6,62,62],[7,2,2],[7,40,40],[7,60,60],[7,62,62],[8,40,40],[8,60,60],[8,62,62],[9,6,6],[12,58,58],[27,57,57],[28,57,57],[39,54,54],[54,22,22],[55,22,22],[56,22,22],[58,23,23],[59,7,7],[59,23,23],[60,23,23],[62,30,30],[64,8,8],[65,8,8],[66,8,8],[69,3,3],[70,3,3]],[[[40,6],[41,6]],[[62,6],[63,6]],[[2,7],[1,7]],[[40,7],[41,7]],[[60,7],[59,7]],[[62,7],[63,7]],[[40,8],[41,8]],[[60,8],[59,8]],[[62,8],[63,8]],[[6,9],[7,9]],[[58,12],[57,12]],[[57,27],[58,27]],[[57,28],[58,28]],[[54,39],[55,39]],[[22,54],[23,54]],[[22,55],[23,55]],[[22,56],[23,56]],[[23,58],[24,58]],[[7,59],[8,59]],[[23,59],[24,59]],[[23,60],[24,60]],[[30,62],[31,62]],[[8,64],[9,64]],[[8,65],[9,65]],[[8,66],[9,66]],[[3,69],[4,69]],[[3,70],[4,70]]],["Data/blue-paldea-opening/Map8006.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8007=>[54,65,[[12,26,26],[12,50,50],[13,48,48],[14,48,48],[15,22,23],[16,23,24],[17,23,23],[18,23,23],[33,51,52],[41,52,52],[49,45,45]],[[[26,12],[25,12]],[[50,12],[51,12]],[[48,13],[47,13]],[[48,14],[47,14]],[[23,18],[22,18]],[[51,33],[50,33]],[[52,33],[52,34]],[[52,41],[52,40]],[[45,49],[45,48]]],["Data/blue-paldea-opening/Map8007.rxdata","Data/blue-paldea-opening/DonorTilesets.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasSixMapsFromFinalPdfQA.rb"]],
    8008=>[56,53,[[8,4,4],[32,15,15],[36,16,16],[36,45,47],[37,43,49],[38,42,43],[38,48,51],[39,17,17],[39,39,43],[39,48,51],[40,34,34],[40,40,43],[40,48,51],[41,33,35],[41,41,44],[41,47,51],[42,20,20],[42,34,35],[42,42,44],[42,48,51],[43,19,20],[43,33,36],[43,43,43],[43,48,51],[44,18,20],[44,31,37],[44,48,51],[45,14,21],[45,32,38],[45,47,53],[46,10,21],[46,32,32],[46,34,39],[46,47,54],[47,6,20],[47,34,41],[47,47,54],[48,6,16],[48,19,19],[48,35,42],[48,46,54],[49,6,15],[49,34,54],[50,7,15],[50,34,54],[51,34,54]],[[[4,8],[4,7]],[[15,32],[14,32]],[[16,36],[15,36]],[[17,39],[18,39]],[[34,40],[35,40]],[[35,41],[36,41]],[[36,43],[37,43]],[[37,44],[38,44]],[[15,45],[15,44]],[[38,45],[39,45]],[[10,46],[9,46]],[[11,46],[11,45]],[[12,46],[12,45]],[[39,46],[40,46]],[[6,47],[5,47]],[[7,47],[7,46]],[[8,47],[8,46]],[[9,47],[9,46]],[[40,47],[40,46]],[[41,47],[42,47]],[[42,48],[42,47]]],["Data/blue-paldea-campaign-android/Map8008.rxdata","Data/blue-paldea-campaign-android/Role8008.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008QA.rb","Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroFinoQA.rb","Data/blue-paldea-integrated-qa/PaldeaAtlasRedMaskP10Map8008CentroCopaQA.rb"]],
    8009=>[196,58,[[18,56,56],[19,56,56],[20,56,56],[21,56,56],[22,56,56],[23,56,56],[24,56,56],[25,56,56],[26,54,54],[26,56,56],[27,56,56],[28,56,56],[29,3,3],[29,52,52],[29,56,56],[30,56,56],[31,9,9],[31,56,56],[32,12,12],[32,56,56],[33,10,10],[33,56,56],[34,9,9],[34,53,54],[34,56,56],[35,52,52],[35,56,56],[36,13,14],[36,56,56],[37,10,10],[37,12,12],[37,56,56],[38,52,52],[38,55,56],[39,56,56],[40,7,7],[40,56,56],[43,5,5],[43,9,9],[44,6,6],[44,9,9],[44,48,48],[44,50,50],[45,44,45],[50,43,43],[52,14,14],[52,42,42]],[[[56,18],[55,18]],[[56,19],[55,19]],[[56,20],[55,20]],[[56,21],[55,21]],[[56,22],[55,22]],[[56,23],[55,23]],[[56,24],[55,24]],[[56,25],[55,25]],[[54,26],[55,26]],[[56,26],[55,26]],[[56,27],[55,27]],[[56,28],[55,28]],[[3,29],[3,30]],[[52,29],[51,29]],[[56,29],[55,29]],[[56,30],[55,30]],[[9,31],[8,31]],[[56,31],[55,31]],[[12,32],[11,32]],[[56,32],[55,32]],[[10,33],[9,33]],[[56,33],[55,33]],[[9,34],[8,34]],[[53,34],[52,34]],[[54,34],[55,34]],[[56,34],[55,34]],[[52,35],[51,35]],[[13,36],[13,37]],[[10,37],[9,37]],[[12,37],[13,37]],[[52,38],[51,38]],[[55,38],[55,39]],[[56,39],[55,39]],[[7,40],[8,40]],[[56,40],[55,40]],[[5,43],[4,43]],[[9,43],[10,43]],[[6,44],[5,44]],[[9,44],[10,44]],[[48,44],[47,44]],[[50,44],[51,44]],[[44,45],[43,45]],[[45,45],[46,45]],[[43,50],[42,50]],[[14,52],[15,52]],[[42,52],[41,52]]],["Data/blue-paldea-campaign-android/Map8009.rxdata","Data/blue-paldea-campaign-android/Role8009.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8010=>[113,56,[[8,9,9],[17,62,62],[19,61,61],[40,1,1],[40,46,46],[41,1,2],[42,1,3],[43,1,5],[44,1,6],[45,1,6],[46,1,6],[47,1,6],[48,1,6],[49,1,10],[49,17,17],[50,9,9],[50,17,29]],[[[9,8],[8,8]],[[62,17],[63,17]],[[61,19],[60,19]],[[46,40],[47,40]],[[2,41],[3,41]],[[3,42],[4,42]],[[4,43],[4,42]],[[17,49],[17,48]]],["Data/blue-paldea-campaign-android/Map8010.rxdata","Data/blue-paldea-campaign-android/Role8010.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
    8011=>[96,53,[[1,2,5],[1,11,15],[2,1,5],[2,11,15],[3,1,5],[3,12,15],[4,1,7],[4,12,15],[5,1,7],[5,13,14],[6,1,3],[6,6,8],[6,13,13],[7,1,3],[7,7,8],[7,13,13],[8,1,3],[8,7,8],[8,16,16],[9,1,8],[9,14,16],[10,1,2],[10,5,9],[10,15,16],[11,1,2],[11,6,9],[11,15,15],[11,17,17],[12,1,2],[12,6,10],[12,15,17],[13,1,6],[13,10,10],[13,16,17],[14,1,6],[14,10,10],[14,16,17],[15,1,2],[15,6,6],[15,10,11],[15,17,17],[16,1,2],[16,6,11],[17,1,2],[17,6,11],[18,1,12],[19,3,12],[20,3,12],[21,3,11],[22,1,10],[23,1,10],[24,1,10],[25,1,13],[26,3,13],[27,3,12],[28,3,12]],[[[7,4],[8,4]],[[12,4],[11,4]],[[7,5],[8,5]],[[8,6],[9,6]],[[8,7],[9,7]],[[8,8],[9,8]],[[8,9],[9,9]],[[14,9],[13,9]],[[9,10],[10,10]],[[10,12],[11,12]],[[15,12],[14,12]],[[11,15],[12,15]]],["Data/blue-paldea-campaign-android/Map8011.rxdata","Data/blue-paldea-campaign-android/Role8011.rxdata","Data/blue-paldea-integrated-qa/PaldeaAtlasFourteenMapsFromFinalPdfQA.rb"]],
  }.freeze

  def self.deep_freeze(value)
    case value
    when Hash
      value.each {|k,v| deep_freeze(k);deep_freeze(v)}
    when Array
      value.each {|v| deep_freeze(v)}
    end
    value.freeze
  end
  deep_freeze(ROWS)

  def self.owner?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  # Explicit integration only. No default paths or boot edits. The trusted QA
  # caller's gate MUST attest that the older Atlas ran on this specific raw/live
  # map object and will not run again afterwards for that load. It also owns
  # authorization and the complete protected target/portal manifest.
  def self.arm!(approved, read_bytes, after_atlas)
    raise ArgumentError,"not authorized QA" unless approved.equal?(true) && owner?
    raise ArgumentError,"missing narrow source/gate" unless read_bytes.respond_to?(:call) && after_atlas.respond_to?(:call)
    raise ArgumentError,"could not verify QA reference files" unless PINS.all? {|name,h|
      bytes=read_bytes.call(name)
      bytes.is_a?(String) && BlueMapIDKalosStartSeal.crypto.sha256(bytes)==h
    }
    Session.new(read_bytes,after_atlas)
  end

  class Session
    def initialize(read_bytes, after_atlas)
      @read_bytes=read_bytes
      @after_atlas=after_atlas
      @receipts={}
    end

    def coordinates(rows)
      rows.flat_map {|y,a,b| (a..b).map {|x| [x,y]}}
    end

    def coord_ok?(a,w,h)
      a.is_a?(Array) && a.length==2 && a.all? {|v| v.is_a?(Integer)} &&
        a[0]>=0 && a[0]<w && a[1]>=0 && a[1]<h
    end

    def floor(table,x,y)
      [table[x,y,0],table[x,y,1],table[x,y,2]]
    end

    def eligible(id, raw, role, live, transfer_cells)
      row=ROWS[id]
      return nil unless row && PaldeaUrbanNaturalGroundAtlasQARev1.owner?
      w,h,runs,anchors,paths=row
      return nil unless defined?(RPG::Map) && raw.is_a?(RPG::Map) && [raw.width,raw.height]==[w,h]
      return nil unless live.respond_to?(:map_id) && live.map_id==id && live.instance_variable_get(:@map).equal?(raw)
      return nil unless role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
        role.priorities[384]==0 && role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
      return nil unless @after_atlas.call(id,raw,live,REFERENCE_ATLAS).equal?(true)
      return nil unless (FOUNDATION+paths).uniq.all? {|p|
        b=@read_bytes.call(p)
        b.is_a?(String) && BlueMapIDKalosStartSeal.crypto.sha256(b)==PINS.fetch(p)
      }
      # Do not guess transits from event names: caller supplies entrance,
      # egress, warp destinations and pending event footprints for this load.
      return nil unless transfer_cells.is_a?(Array) && transfer_cells.all? {|p| coord_ok?(p,w,h)}
      protected_cells=transfer_cells.dup
      [raw.events,live.events].each {|ev|
        ev.each_value {|entity| protected_cells << [entity.x,entity.y]}
      }
      return nil unless protected_cells.all? {|p| coord_ok?(p,w,h)}
      danger={}
      protected_cells.each {|x,y|(-2..2).each {|i|(-2..2).each {|j|danger[[x+i,y+j]]=true}}}
      cells=coordinates(runs)
      return nil unless cells.uniq.length==cells.length && cells.all? {|x,y|
        x>0 && x<w-1 && y>0 && y<h-1 && !danger[[x,y]]
      }
      table=raw.data
      return nil unless anchors.all? {|from,to|
        ((from[0]-to[0]).abs+(from[1]-to[1]).abs)==1 && cells.include?(from) &&
          coord_ok?(to,w,h) && !danger[to] && floor(table,to[0],to[1])==NEW
      }
      [table,cells]
    end

    def apply!(id, raw, role, live, transfer_cells)
      result=eligible(id,raw,role,live,transfer_cells)
      return :refused unless result
      table,cells=result
      return :already_open if cells.all? {|x,y| floor(table,x,y)==NEW}
      # Mixed state is refused intentionally; never repair a speculative
      # partially changed map or close somebody else's existing floor.
      return :preimage_mismatch unless cells.all? {|x,y| floor(table,x,y)==OLD}
      mutate(table,cells,OLD,NEW)
      @receipts[id]=[raw,table,cells]
      :opened
    end

    def rollback!(id,raw,role,live,transfer_cells)
      receipt=@receipts[id]
      return :no_receipt unless receipt && receipt[0].equal?(raw)
      result=eligible(id,raw,role,live,transfer_cells)
      return :refused unless result
      table,cells=result
      return :refused unless receipt[1].equal?(table) && receipt[2]==cells &&
        cells.all? {|x,y| floor(table,x,y)==NEW}
      mutate(table,cells,NEW,OLD)
      @receipts.delete(id)
      :reverted
    end

    private

    def mutate(table,cells,before,after)
      attempted=[]
      begin
        cells.each {|x,y|
          raise "urban floor pre-image changed during write" unless floor(table,x,y)==before
          attempted << [x,y]
          table[x,y,0]=after[0]
          raise "urban floor readback differs" unless floor(table,x,y)==after
        }
      rescue StandardError,ScriptError
        attempted.reverse_each {|x,y|
          table[x,y,0]=before[0] unless floor(table,x,y)==before
          raise "urban floor rollback readback differs" unless floor(table,x,y)==before
        }
        raise
      end
    end
  end
end


# Integration candidate for the clone after the R110/casa verified installation.
# All prior Atlas hooks execute first; this module has no encounter registration.
module PaldeaUrbanNaturalGroundAtlasQARev1
  CURRENT_BOOT_PREIMAGE="62a90b4ee7c2e33450bfff6722b24c86e10ba623ca49697d9bad278b3139c20b".freeze
  CLONE_MARKER="41f895d8ef4bf390165c638e26b4d643e3bbb7eb9977ecfe".freeze
  MARKER_PATH="Data/blue-paldea-disposable/copy.marker".freeze
  KNOWN_PROTECTED={8000=>[[12,17],[13,9],[13,10],[13,17],[14,15],[19,14],[32,0],[32,1],[49,18],[50,18],[51,18],[54,16],[61,16]].freeze,8001=>[[16,7],[16,8],[24,0],[37,24],[38,24],[40,37]].freeze,8002=>[[0,50],[1,50],[37,66],[38,66],[41,66],[42,66],[47,46],[49,24],[49,25],[49,30],[49,40],[49,41],[49,42],[49,43],[49,46],[49,88],[50,47],[51,30],[51,46],[54,72],[55,72],[59,26],[60,27],[98,46],[99,46]].freeze,8003=>[[1,23],[4,35],[5,35],[34,18],[34,19],[35,10],[35,11],[36,17],[39,20],[40,20],[40,24],[40,25],[41,13],[47,14],[47,15],[47,16],[48,19],[48,20],[53,14],[67,26],[68,26],[90,19],[90,20],[92,9],[94,9],[94,10]].freeze,8004=>[[0,29],[1,29],[4,28],[9,41],[11,34],[12,34],[13,30],[13,31],[16,27],[16,32],[17,34],[24,41],[25,38],[26,36],[26,38],[28,40],[29,45],[31,38],[31,39],[33,34],[44,37],[44,38]].freeze,8005=>[[33,58],[33,64],[34,58],[35,65],[41,44],[41,45],[43,39],[46,54],[47,42],[47,56],[47,60],[48,60],[49,52],[49,53],[67,12],[68,12],[114,20],[114,21],[115,9],[115,10]].freeze,8006=>[[0,39],[1,39],[30,35],[31,35],[32,38],[33,38],[33,42],[34,42],[36,24],[36,25],[37,40],[37,41],[40,38],[62,67],[63,67],[86,20],[86,21],[87,9],[87,10]].freeze,8007=>[[29,41],[31,41],[33,41],[48,42],[48,47],[49,42],[49,47],[51,15],[52,15],[52,16],[53,16]].freeze,8008=>[[0,17],[1,17]].freeze,8009=>[[17,34],[17,35],[25,56],[25,57],[28,35],[29,35],[29,40],[29,41],[31,34],[34,33],[37,30],[37,31],[40,33],[42,35],[43,32],[43,33],[79,9],[79,20],[79,21],[116,16],[117,25],[117,26],[118,12],[120,15],[121,15],[186,14],[188,18],[188,19]].freeze,8010=>[[17,24],[18,24],[42,27],[44,25],[44,26],[44,29],[48,21],[48,22],[48,31],[49,30],[94,9],[94,20],[94,21]].freeze,8011=>[[20,24],[20,25],[24,36],[25,36],[25,38],[26,36],[28,35],[30,35],[31,37],[33,35],[77,9],[77,20],[77,21]].freeze}.freeze
  KNOWN_PROTECTED.each_value {|rows| rows.each(&:freeze)}
  FINAL_ATLAS={
    8000=>["PaldeaAtlasEightMapsFromFinalPdfQA"],
    8001=>["PaldeaAtlasRedMaskP03Map8001QA","PaldeaAtlasRedMaskP03Map8001CentroQA"],
    8002=>["PaldeaAtlasEightMapsFromFinalPdfQA"],
    8003=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8004=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8005=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8006=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8007=>["PaldeaAtlasSixMapsFromFinalPdfQA"],
    8008=>["PaldeaAtlasRedMaskP10Map8008QA","PaldeaAtlasRedMaskP10Map8008CentroFinoQA","PaldeaAtlasRedMaskP10Map8008CentroCopaQA"],
    8009=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8010=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"],
    8011=>["PaldeaAtlasFourteenMapsFromFinalPdfQA"]
  }.freeze
  def self.marker_ok?
    owner? && File.file?(MARKER_PATH) && !File.symlink?(MARKER_PATH) &&
      File.binread(MARKER_PATH).strip==CLONE_MARKER
  end
  def self.atlas_bound?(id)
    names=FINAL_ATLAS[id]
    names && names.all? {|n| Object.const_defined?(n,false) &&
      Object.const_get(n,false).instance_variable_get(:@enabled)==true}
  end
  def self.apply_live!(live)
    return unless @enabled && live.is_a?(Game_Map) && ROWS.key?(live.map_id) && marker_ok?
    id=live.map_id
    raw=live.instance_variable_get(:@map)
    return unless atlas_bound?(id) && raw.is_a?(RPG::Map)
    return unless live.respond_to?(:passages) && live.respond_to?(:priorities) && live.respond_to?(:terrain_tags)
    # The gate is true solely for the exact object in this post-super callback.
    scope=[id,raw,live]
    @scope=scope
    result=@session.apply!(id,raw,live,live,KNOWN_PROTECTED.fetch(id))
    Paldea02.note("PALDEA_URBAN_GROUND_977 map=#{id} result=#{result}") unless result==:already_open
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_URBAN_GROUND_977_SKIPPED",e)
  ensure
    @scope=nil if scope && @scope.equal?(scope)
  end
  module AfterSetup
    def setup(id,*args,&block)
      result=super
      PaldeaUrbanNaturalGroundAtlasQARev1.apply_live!(self) if PaldeaUrbanNaturalGroundAtlasQARev1::ROWS.key?(id)
      result
    end
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each {|live| PaldeaUrbanNaturalGroundAtlasQARev1.apply_live!(live)}
      end
      result
    end
  end
  def self.bind!
    return false unless marker_ok? && FINAL_ATLAS.keys.all? {|id|atlas_bound?(id)}
    reader=proc {|path| File.binread(path) if PINS.key?(path) && File.file?(path) && !File.symlink?(path)}
    gate=proc {|id,raw,live,atlas| atlas==REFERENCE_ATLAS && marker_ok? &&
      @scope && @scope[0]==id && @scope[1].equal?(raw) && @scope[2].equal?(live) && atlas_bound?(id)}
    @session=arm!(true,reader,gate)
    @enabled=true
    Game_Map.prepend(AfterSetup) unless Game_Map.ancestors.include?(AfterSetup)
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_URBAN_GROUND_977_MODULE_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_URBAN_GROUND_977_BIND_SKIPPED",e)
    false
  end
end
PaldeaUrbanNaturalGroundAtlasQARev1.bind!
