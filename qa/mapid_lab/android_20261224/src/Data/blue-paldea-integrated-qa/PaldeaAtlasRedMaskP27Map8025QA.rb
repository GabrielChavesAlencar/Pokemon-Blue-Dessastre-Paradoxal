# frozen_string_literal: true
# Clone QA: Atlas final/vermelho; altera somente a primeira camada do mapa 8025.
module PaldeaAtlasRedMaskP27Map8025QA
  MAP=8025
  SIZE=[72,49].freeze
  OPEN=[[1,1,41],[2,1,41],[3,1,21],[3,24,41],[4,1,21],[4,25,31],[4,37,41],[5,1,21],[5,24,31],[5,37,42],[6,1,31],[6,37,42],[7,1,31],[7,33,33],[7,35,42],[8,1,7],[8,10,43],[9,1,44],[10,1,45],[11,1,46],[12,1,29],[12,31,47],[13,1,51],[14,1,54],[14,56,56],[14,62,62],[15,1,6],[15,9,29],[15,33,42],[15,46,56],[15,62,62],[16,1,6],[16,9,9],[16,12,29],[16,33,42],[16,46,56],[16,62,62],[17,1,6],[17,9,9],[17,13,29],[17,34,43],[17,45,50],[17,53,62],[18,1,9],[18,12,30],[18,34,50],[18,54,58],[18,60,61],[19,1,3],[19,6,30],[19,34,38],[19,41,50],[19,53,60],[20,1,3],[20,6,24],[20,27,38],[20,42,43],[20,46,52],[20,54,59],[21,1,3],[21,6,11],[21,14,24],[21,27,39],[21,45,51],[21,55,57],[22,1,11],[22,15,40],[22,42,43],[22,45,51],[22,55,57],[23,1,3],[23,5,11],[23,14,40],[23,42,43],[23,45,56],[24,1,2],[24,6,33],[24,35,56],[25,1,2],[25,6,32],[25,36,40],[25,44,51],[25,55,55],[26,1,21],[26,23,32],[26,36,40],[26,44,49],[26,55,55],[27,1,21],[27,24,41],[27,43,44],[27,48,49],[27,52,52],[27,54,55],[28,1,15],[28,18,18],[28,20,20],[28,24,44],[28,48,49],[28,52,56],[29,1,15],[29,22,22],[29,25,41],[29,44,45],[29,47,54],[30,1,17],[30,21,22],[30,25,25],[30,27,40],[30,44,48],[30,52,53],[31,1,24],[31,30,41],[31,44,48],[31,52,54],[31,57,57],[32,1,24],[32,30,49],[32,51,57],[33,1,2],[33,4,21],[33,24,57],[34,1,3],[34,5,58],[35,1,4],[35,6,60],[36,1,5],[36,7,60],[37,1,6],[37,8,58],[37,61,62],[38,1,7],[38,10,19],[38,30,58],[38,61,66],[39,1,9],[39,12,15],[39,25,28],[39,32,35],[39,38,58],[39,61,67],[40,1,11],[40,16,31],[40,39,68],[41,1,36],[41,41,63],[41,66,70],[42,1,38],[42,42,60],[42,63,63],[42,66,70],[43,1,40],[43,55,59],[43,63,63],[43,66,70],[44,1,48],[44,50,60],[44,63,68],[45,1,59],[45,62,67],[46,1,61],[46,63,67],[47,1,67]].freeze
  BLOCK=[[0,0,71],[1,0,0],[1,42,71],[2,0,0],[2,42,71],[3,0,0],[3,22,23],[3,42,71],[4,0,0],[4,22,24],[4,32,36],[4,42,71],[5,0,0],[5,22,23],[5,32,36],[5,43,71],[6,0,0],[6,32,36],[6,43,71],[7,0,0],[7,32,32],[7,34,34],[7,43,71],[8,0,0],[8,44,71],[9,0,0],[9,45,71],[10,0,0],[10,46,71],[11,0,0],[11,47,71],[12,0,0],[12,48,71],[13,0,0],[13,52,71],[14,0,0],[14,57,61],[14,63,71],[15,0,0],[15,7,8],[15,30,32],[15,43,45],[15,57,61],[15,63,71],[16,0,0],[16,7,8],[16,10,11],[16,30,32],[16,43,45],[16,57,61],[16,63,71],[17,0,0],[17,7,8],[17,10,12],[17,30,33],[17,44,44],[17,51,52],[17,63,71],[18,0,0],[18,10,11],[18,31,33],[18,51,53],[18,62,71],[19,0,0],[19,4,5],[19,31,33],[19,39,40],[19,51,52],[19,61,71],[20,0,0],[20,4,5],[20,25,26],[20,39,41],[20,44,45],[20,53,53],[20,60,71],[21,0,0],[21,4,5],[21,12,13],[21,40,40],[21,43,44],[21,52,54],[21,58,71],[22,0,0],[22,12,14],[22,52,54],[22,58,71],[23,0,0],[23,4,4],[23,12,13],[23,57,71],[24,0,0],[24,3,5],[24,34,34],[24,57,71],[25,0,0],[25,3,5],[25,33,35],[25,41,43],[25,52,54],[25,56,71],[26,0,0],[26,22,22],[26,33,35],[26,41,43],[26,50,54],[26,56,71],[27,0,0],[27,22,23],[27,42,42],[27,45,47],[27,50,51],[27,53,53],[27,56,71],[28,0,0],[28,16,17],[28,19,19],[28,21,23],[28,45,47],[28,50,51],[28,57,71],[29,0,0],[29,16,21],[29,23,24],[29,42,43],[29,46,46],[29,55,71],[30,0,0],[30,18,20],[30,23,24],[30,26,26],[30,41,43],[30,49,51],[30,54,71],[31,0,0],[31,25,29],[31,42,43],[31,49,51],[31,55,56],[31,58,71],[32,0,0],[32,25,29],[32,50,50],[32,58,71],[33,0,0],[33,22,23],[33,58,71],[34,0,0],[34,59,71],[35,0,0],[35,61,71],[36,0,0],[36,6,6],[36,61,71],[37,0,0],[37,7,7],[37,59,60],[37,63,71],[38,0,0],[38,8,8],[38,20,29],[38,59,60],[38,67,71],[39,0,0],[39,10,11],[39,16,17],[39,19,24],[39,29,30],[39,36,37],[39,59,60],[39,68,71],[40,0,0],[40,12,15],[40,35,38],[40,69,71],[41,0,0],[41,37,40],[41,64,65],[41,71,71],[42,0,0],[42,39,41],[42,61,62],[42,64,65],[42,71,71],[43,0,0],[43,41,47],[43,52,54],[43,60,62],[43,64,65],[43,71,71],[44,0,0],[44,49,49],[44,61,62],[44,69,71],[45,0,0],[45,68,71],[46,0,0],[46,68,71],[47,0,0],[47,68,71],[48,0,71]].freeze
  EVENTS={1=>[55,14],2=>[59,18]}.freeze
  PINS={"Graphics/Pictures/PaldeaApproved8025/000.png"=>"7eced1715761c6f972017ff9a3e5ce3d7c8b2225d1f1ff57e3296aec40c90894","Graphics/Pictures/PaldeaApproved8025/001.png"=>"31cf82d3bcbf3e50a6d73ab715d565dc6ed6590db71ad6c3eee13e82ec3270aa","Graphics/Pictures/PaldeaApproved8025/002.png"=>"fa802a3d61d26292d545b7e9276332e10fe050b6099da75eda889371d42c35b9","Graphics/Pictures/PaldeaApproved8025/003.png"=>"2ffb46cde33fa8e948e74364c334fc85fc5d5a2aecde8ca243e0d4cddb68cabc","Graphics/Pictures/PaldeaApproved8025/004.png"=>"ae2e5bce86c7f82f2bdcc0cf7d3ef7d7b240567d6fa3f9800dde45b94278e1bd","Graphics/Pictures/PaldeaApproved8025/005.png"=>"34358ca1ad14e076db1283e7efbecd93a6479d18fbe6f4eebfe5b400e13225d7","Graphics/Pictures/PaldeaApproved8025/006.png"=>"8a1d960801b64ac82a0f398af3f003d496e68326ee7b00d95e0d8415cef59d5d","Graphics/Pictures/PaldeaApproved8025/007.png"=>"4e16625795893b4133b942d188c4d9bed7fdf8d463e46c72b42f390befbb851b","Graphics/Pictures/PaldeaApproved8025/008.png"=>"4de84ebfaebde74ef34b68e463b3f01f6da63cf63deb90d6820ac073eead5623","Graphics/Pictures/PaldeaApproved8025/009.png"=>"8597a2d8e1e189d86cf88bc5fabd53d6863e7d096941a5f5e29eedee8944e311","Graphics/Pictures/PaldeaApproved8025/010.png"=>"a5e4dc058ae4119974f9fe2a6178ccd80af0cb89c5ae6cdb76504931c98c5b36","Graphics/Pictures/PaldeaApproved8025/011.png"=>"7fc328abf150cb300adc9dd8fd6e36b648cf6bc7ba28323b262696577c2c394f","Graphics/Pictures/PaldeaApproved8025/012.png"=>"45cb499f386a38677a3229ed52b1e130b26581a7f4f26b1c247bc36f604375d0","Graphics/Pictures/PaldeaApproved8025/013.png"=>"9ea80cc280ee063e5dca1864f028d1825b229f786a6e033cab47ead49a1e8fa2","Graphics/Pictures/PaldeaApproved8025/014.png"=>"564851ecf795e9950b86b01c11b13989e843d6c37bbace07d9526740469d4d7a","Graphics/Pictures/PaldeaApproved8025/015.png"=>"b53eceeeccf2cec7eb8696031f7a315d12137258acf1045ebb0fe3dbc854051c","Graphics/Pictures/PaldeaApproved8025/016.png"=>"8ab0f58e38e9ef71fabd5bb9b82d6a5e111683e10308a7e38ff47e07da03c93c","Graphics/Pictures/PaldeaApproved8025/017.png"=>"52a68aca98f649582092d1f4119e2843ecf4180c92331da70e53d0e2522b31af","Graphics/Pictures/PaldeaApproved8025/018.png"=>"9be0fa3fa7c5bf5f2af2812544cfac26573e68be81a1d8b97fb1f8fbc41f4ca9","Graphics/Pictures/PaldeaApproved8025/019.png"=>"3a8fac33f042e6114571547ec255af0c5b37cccb41da64a07317b71fc3806ed9","Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8","Data/blue-paldea-campaign-android/Map8025.rxdata"=>"7c5f011361e1a6d1b0c2d1d6fec28e710110d6ab3285677c29acd08395e3ab1b","Data/blue-paldea-campaign-android/Role8025.rxdata"=>"8fb60f545108b690261ec44961ca74b73eb38e6f6b9a2e5667af85724d63c8c1","Data/blue-paldea-integrated-qa/PaldeaFreeWalkCaph8025QA.rb"=>"7dec216d1f0ef636116f54812d1dc6795911ba15eeb8b6d18c077fdb67fe7bb8"}.freeze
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
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P27 map=#{MAP} changes=#{changed.length}") unless changed.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P27_ERROR",e)
    false
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if PaldeaAtlasRedMaskP27Map8025QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaAtlasRedMaskP27Map8025QA::MAP
          PaldeaAtlasRedMaskP27Map8025QA.apply!(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_atlas_red_mask_p27_8025_qa,
      proc{|id,raw,role| PaldeaAtlasRedMaskP27Map8025QA.apply!(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_ATLAS_RED_MASK_P27_READY")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_ATLAS_RED_MASK_P27_DISABLED",e)
    false
  end
end
PaldeaAtlasRedMaskP27Map8025QA.bind!
