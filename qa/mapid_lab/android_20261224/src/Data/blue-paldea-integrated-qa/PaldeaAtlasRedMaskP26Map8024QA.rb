# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8024.
module PaldeaAtlasRedMaskP26Map8024QA
  MAP=8024
  SIZE=[70,61].freeze
  OPEN=[[1,19,27],[2,19,28],[3,20,21],[3,25,28],[4,21,21],[4,25,28],[5,21,21],[5,24,28],[6,18,27],[7,16,29],[8,14,31],[8,36,39],[9,13,42],[9,44,46],[10,11,34],[10,36,53],[11,12,25],[11,28,33],[11,37,38],[11,40,56],[12,12,25],[12,29,33],[12,37,37],[12,41,57],[13,12,25],[13,28,29],[13,32,37],[13,41,52],[13,56,58],[14,12,19],[14,21,29],[14,32,33],[14,36,52],[14,56,60],[15,11,19],[15,22,25],[15,28,29],[15,32,33],[15,36,39],[15,41,52],[15,56,56],[15,59,60],[16,11,19],[16,22,22],[16,24,24],[16,28,33],[16,36,38],[16,42,49],[16,56,56],[16,60,61],[17,10,21],[17,25,25],[17,28,32],[17,34,38],[17,42,49],[17,56,56],[17,59,60],[18,10,21],[18,25,32],[18,35,35],[18,37,48],[18,58,60],[18,64,64],[19,11,32],[19,38,38],[19,40,48],[19,59,61],[19,63,64],[20,11,24],[20,27,34],[20,41,42],[20,45,49],[20,58,60],[20,62,64],[21,11,24],[21,30,37],[21,41,41],[21,45,49],[21,60,60],[21,63,64],[22,11,24],[22,32,34],[22,36,42],[22,44,49],[22,60,60],[22,63,64],[23,11,27],[23,32,33],[23,39,48],[23,51,51],[23,56,57],[23,60,63],[24,11,25],[24,28,29],[24,32,33],[24,39,47],[24,51,61],[25,10,24],[25,28,36],[25,39,47],[25,51,61],[26,10,25],[26,28,44],[26,48,60],[27,10,17],[27,19,44],[27,48,56],[27,58,60],[28,11,16],[28,20,21],[28,29,45],[28,47,55],[28,59,60],[29,11,16],[29,20,21],[29,30,46],[29,49,55],[29,59,60],[30,11,21],[30,27,27],[30,29,46],[30,49,59],[31,11,41],[31,44,46],[31,49,58],[32,10,40],[32,44,58],[33,9,41],[33,43,61],[34,8,26],[34,29,29],[34,31,61],[35,8,23],[35,31,62],[36,9,23],[36,26,26],[36,28,28],[36,31,63],[37,9,23],[37,25,64],[38,8,57],[38,60,65],[39,8,21],[39,25,25],[39,28,48],[39,50,66],[40,7,21],[40,28,68],[41,6,22],[41,24,25],[41,28,68],[42,5,68],[43,5,68],[44,4,68],[45,3,10],[45,13,68],[46,2,10],[46,14,68],[47,1,10],[47,13,22],[47,25,44],[47,46,62],[47,65,68],[48,1,8],[48,11,22],[48,25,43],[48,47,60],[48,64,68],[49,1,8],[49,12,20],[49,22,22],[49,25,33],[49,36,44],[49,46,59],[49,61,62],[49,64,68],[50,1,8],[50,11,17],[50,23,32],[50,36,59],[50,61,62],[50,64,68],[51,1,12],[51,15,17],[51,22,33],[51,36,68],[52,1,8],[52,13,68],[53,1,8],[53,11,11],[53,13,16],[53,18,19],[53,23,40],[53,42,68],[54,1,8],[54,11,13],[54,19,19],[54,23,40],[54,43,68],[55,3,13],[55,19,20],[55,22,40],[55,44,68],[56,1,3],[56,5,14],[56,16,39],[56,44,68],[57,1,5],[57,10,40],[57,45,68],[58,1,11],[58,20,68],[59,1,68]].freeze
  BLOCK=[[0,0,69],[1,0,18],[1,28,69],[2,0,18],[2,29,69],[3,0,1],[3,3,5],[3,7,15],[3,17,19],[3,22,24],[3,29,69],[4,0,20],[4,22,24],[4,29,69],[5,0,20],[5,22,23],[5,29,69],[6,0,17],[6,28,69],[7,0,15],[7,30,69],[8,0,13],[8,32,35],[8,40,69],[9,0,12],[9,43,43],[9,47,69],[10,0,1],[10,3,10],[10,35,35],[10,54,69],[11,0,4],[11,6,11],[11,26,27],[11,34,36],[11,39,39],[11,57,69],[12,0,11],[12,26,28],[12,34,36],[12,38,40],[12,58,69],[13,0,11],[13,26,27],[13,30,31],[13,38,40],[13,53,55],[13,59,69],[14,0,11],[14,30,31],[14,34,35],[14,53,55],[14,61,69],[15,0,10],[15,20,21],[15,26,27],[15,30,31],[15,34,35],[15,40,40],[15,53,55],[15,57,58],[15,61,69],[16,0,3],[16,5,10],[16,20,21],[16,23,23],[16,25,27],[16,34,35],[16,39,41],[16,50,55],[16,57,59],[16,62,69],[17,0,3],[17,5,9],[17,22,24],[17,26,27],[17,33,33],[17,39,41],[17,50,55],[17,57,58],[17,61,69],[18,0,9],[18,22,24],[18,33,34],[18,36,36],[18,49,57],[18,61,63],[18,65,69],[19,0,9],[19,33,37],[19,39,39],[19,49,58],[19,62,62],[19,65,69],[20,0,9],[20,25,26],[20,35,40],[20,43,44],[20,50,57],[20,61,61],[20,65,69],[21,0,9],[21,25,29],[21,38,40],[21,42,44],[21,50,59],[21,61,62],[21,65,69],[22,0,9],[22,25,31],[22,35,35],[22,43,43],[22,50,59],[22,61,62],[22,65,69],[23,0,9],[23,28,31],[23,34,38],[23,49,50],[23,52,55],[23,58,59],[23,64,69],[24,0,9],[24,26,27],[24,30,31],[24,34,38],[24,48,50],[24,62,69],[25,0,9],[25,25,27],[25,37,38],[25,48,50],[25,62,69],[26,0,9],[26,26,27],[26,45,47],[26,61,69],[27,0,9],[27,18,18],[27,45,47],[27,57,57],[27,61,69],[28,0,9],[28,17,19],[28,22,28],[28,46,46],[28,56,58],[28,61,69],[29,0,10],[29,17,19],[29,22,29],[29,47,48],[29,56,58],[29,61,69],[30,0,4],[30,6,10],[30,22,26],[30,28,28],[30,47,48],[30,60,69],[31,0,9],[31,42,43],[31,47,48],[31,59,69],[32,0,9],[32,41,43],[32,59,69],[33,0,8],[33,42,42],[33,62,69],[34,0,7],[34,27,28],[34,30,30],[34,62,69],[35,0,7],[35,24,30],[35,63,69],[36,0,8],[36,24,25],[36,27,27],[36,29,30],[36,64,69],[37,0,3],[37,6,6],[37,8,8],[37,24,24],[37,65,69],[38,0,7],[38,66,69],[39,0,7],[39,22,24],[39,26,27],[39,67,69],[40,0,6],[40,22,27],[40,69,69],[41,0,4],[41,23,23],[41,26,27],[41,69,69],[42,0,4],[42,69,69],[43,0,4],[43,69,69],[44,0,1],[44,3,3],[44,69,69],[45,0,2],[45,11,12],[45,69,69],[46,0,1],[46,11,13],[46,69,69],[47,0,0],[47,11,12],[47,23,24],[47,45,45],[47,63,64],[47,69,69],[48,0,0],[48,9,10],[48,23,24],[48,44,46],[48,62,63],[48,69,69],[49,0,0],[49,9,11],[49,21,21],[49,23,24],[49,34,35],[49,45,45],[49,63,63],[49,69,69],[50,0,0],[50,9,10],[50,18,22],[50,33,35],[50,69,69],[51,0,0],[51,18,21],[51,34,35],[51,69,69],[52,0,0],[52,9,12],[52,69,69],[53,0,0],[53,9,10],[53,12,12],[53,17,17],[53,20,22],[53,41,41],[53,69,69],[54,0,0],[54,9,10],[54,14,18],[54,20,22],[54,41,42],[54,69,69],[55,0,1],[55,14,18],[55,21,21],[55,41,43],[55,69,69],[56,0,0],[56,4,4],[56,15,15],[56,40,43],[56,69,69],[57,0,0],[57,6,9],[57,42,43],[57,69,69],[58,0,0],[58,12,18],[58,69,69],[59,0,0],[59,69,69],[60,0,69]].freeze
  EVENTS={}.freeze
  PINS={"Data/blue-paldea-campaign-android/Map8024.rxdata"=>"c24be947f5ebea1fa28bb757bbfe47df291ca791d149b8827e6fee277ea7acdc","Data/blue-paldea-integrated-qa/PaldeaFreeWalkNorteOne8024QA.rb"=>"a7c0f00a072f448c17e3c039f4234e5cae8ba1c26c862204df89aa9c7d7de9d1","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Role8024.rxdata"=>"35e9f7559d273b8d4b8ea58d0437b0356a0545306dffb86ae4737f2db0b9a7aa","Graphics/Pictures/PaldeaApproved8024/000.png"=>"734da61942cba6f2ea3b561d013ffec32e7954da04ca6284a66c3d5e0bcfb03f","Graphics/Pictures/PaldeaApproved8024/001.png"=>"5e72cc736348d2be9feab4eaea3ef545159e29ddc5733aa64f06cd32673efe7f","Graphics/Pictures/PaldeaApproved8024/002.png"=>"ca797a9d121007027d85c221b1125a67ca9fea8f9fd205a72ef4da280355ef77","Graphics/Pictures/PaldeaApproved8024/003.png"=>"69cc489bfc52450ec013b1bcfb43de0e6bbc63a107f44dc0709460f3888b9b6d","Graphics/Pictures/PaldeaApproved8024/004.png"=>"402424d47ba1dc791e612587f2d004d8382a1c75ae761f180d285541a22d80e6","Graphics/Pictures/PaldeaApproved8024/005.png"=>"4d74b5fb44740581b5ae4917efb1a5ff76acdb7677849172bb907cf1ab25c598","Graphics/Pictures/PaldeaApproved8024/006.png"=>"e825f7a04f967de486b7719651af6a0b470abf14dda6f9950944a2689ee5e771","Graphics/Pictures/PaldeaApproved8024/007.png"=>"b3de974e5405ef66413cc1c655934afa40bba0ba72330ac7c439a99484a11aaf","Graphics/Pictures/PaldeaApproved8024/008.png"=>"a205e09e60a6ae9b065d41d805671f0fa396509cf680a9e3c4f824d025b39edf","Graphics/Pictures/PaldeaApproved8024/009.png"=>"a6eaee0777418b32c764ba3dbeb2095ee0e709dca8afaf65993db61f3419e801","Graphics/Pictures/PaldeaApproved8024/010.png"=>"31925a916eb61dace8e5ecab2ae58ea1390b6db650c7b4beb5e526086c9efaeb","Graphics/Pictures/PaldeaApproved8024/011.png"=>"2085f62e1817ad4dc015fa355a3e621d882bae190d083b2d68b45fbed72513c7","Graphics/Pictures/PaldeaApproved8024/012.png"=>"3473bf01173d18ea905221f65e875279e5c4a3d35eae88cf59c144884aaf97b7","Graphics/Pictures/PaldeaApproved8024/013.png"=>"002198dada2d9280c936890ed2954825340c17aa5a42edeb838588f3d5ed638b","Graphics/Pictures/PaldeaApproved8024/014.png"=>"4624042e9909386b46127e89863a31d3b33ce9beb3e958ee970de379d28c3392","Graphics/Pictures/PaldeaApproved8024/015.png"=>"d5312210190593ca6973e3c903fd145983119dd42ec7ae548a1309b7170160d1","Graphics/Pictures/PaldeaApproved8024/016.png"=>"6bae1cf548414d9f9fbdbea961f0af654b0703412194c87dadf9bce2cf3c135e","Graphics/Pictures/PaldeaApproved8024/017.png"=>"dc1550bd0fcd9111da047692c76c5538acb1d5cf67917a70a2bb5ceab41dc9ad","Graphics/Pictures/PaldeaApproved8024/018.png"=>"0397c6bf3f3d8854d289e70bf27cf1387d002c1169e0b37b5721d94bd97f1f89","Graphics/Pictures/PaldeaApproved8024/019.png"=>"0a0028984a5998f85709402a478e51914b4e145a0e17c2371295764e2e0832fc"}.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply!(id, raw, role, live=nil)
    return false unless @enabled && id==MAP && owned? &&
      defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(MAP) &&
      PaldeaIntegrated.zoom(MAP)==1 && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE
    return false unless role && (role.passages[384]&15)==15 &&
      (role.passages[385]&15)==0 && role.priorities[384]==0 &&
      role.priorities[385]==0 && role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false unless EVENTS.all?{|i,v| e=raw.events[i]; e && [e.x,e.y]==v}
    occupied={}
    raw.events.each_value{|e| occupied[[e.x,e.y]]=true}
    live.events.each_value{|e| occupied[[e.x,e.y]]=true} if live
    data=raw.data
    changes=[]
    [[OPEN,385],[BLOCK,384]].each do |rows,value|
      rows.each do |y,a,b|
        (a..b).each do |x|
          next if occupied[[x,y]]
          before=data[x,y,0]
          return false unless (before==384 || before==385) && data[x,y,1]==0 && data[x,y,2]==0
          changes << [x,y,before,value] unless before==value
        end
      end
    end
    changed=[]
    begin
      changes.each do |x,y,before,v|
        data[x,y,0]=v
        changed << [x,y,before]
      end
    rescue StandardError,ScriptError
      changed.reverse_each{|x,y,before| data[x,y,0]=before}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P26 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P26_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP26Map8024QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP26Map8024QA::MAP
          PaldeaAtlasRedMaskP26Map8024QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each{|path,digest| PaldeaAndroidDisposableProfile.verify!(path,digest,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p26_8024_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP26Map8024QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P26_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P26_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP26Map8024QA.bind!
