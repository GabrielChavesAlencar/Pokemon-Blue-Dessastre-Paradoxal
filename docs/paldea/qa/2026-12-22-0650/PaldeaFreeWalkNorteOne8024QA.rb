# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkNorteOne8024QA
  SPEC={
    8024=>[70,61,2555,"c24be947f5ebea1fa28bb757bbfe47df291ca791d149b8827e6fee277ea7acdc",[
      [1,19,27],[2,19,28],[3,20,21],[3,25,28],[4,21,21],[4,25,28],[5,21,21],[5,24,28],[6,18,27],[7,17,29],
      [8,16,31],[8,36,39],[9,13,42],[9,44,46],[10,12,34],[10,36,53],[11,12,25],[11,28,33],[11,37,38],[11,40,56],
      [12,12,25],[12,29,33],[12,37,37],[12,41,57],[13,12,25],[13,28,29],[13,32,37],[13,41,52],[13,56,58],[14,12,19],
      [14,21,29],[14,32,33],[14,36,52],[14,56,60],[15,12,19],[15,22,25],[15,28,29],[15,32,33],[15,36,39],[15,41,52],
      [15,56,56],[15,59,60],[16,11,19],[16,22,22],[16,24,24],[16,28,33],[16,36,38],[16,42,49],[16,56,56],[16,60,61],
      [17,10,21],[17,25,25],[17,28,32],[17,34,38],[17,42,49],[17,56,56],[17,59,60],[18,10,21],[18,25,32],[18,35,35],
      [18,37,48],[18,58,60],[18,64,64],[19,11,32],[19,38,38],[19,40,48],[19,59,61],[19,63,64],[20,11,24],[20,27,34],
      [20,41,42],[20,45,49],[20,58,60],[20,62,64],[21,11,24],[21,30,37],[21,41,41],[21,45,49],[21,60,60],[21,63,64],
      [22,11,24],[22,32,34],[22,36,42],[22,44,49],[22,60,60],[22,63,64],[23,11,27],[23,32,33],[23,39,48],[23,51,51],
      [23,56,57],[23,60,63],[24,11,25],[24,28,29],[24,32,33],[24,39,47],[24,51,61],[25,10,24],[25,28,36],[25,39,47],
      [25,51,61],[26,10,25],[26,28,44],[26,48,60],[27,10,17],[27,19,44],[27,48,56],[27,58,60],[28,11,16],[28,20,21],
      [28,29,45],[28,47,55],[28,59,60],[29,11,16],[29,20,21],[29,30,46],[29,49,55],[29,59,60],[30,11,21],[30,27,27],
      [30,29,46],[30,49,59],[31,11,41],[31,44,46],[31,49,58],[32,10,40],[32,44,58],[33,9,21],[33,24,41],[33,43,61],
      [34,8,21],[34,23,26],[34,29,29],[34,31,61],[35,8,21],[35,23,23],[35,31,62],[36,9,20],[36,23,23],[36,26,26],
      [36,28,28],[36,31,63],[37,9,20],[37,22,23],[37,25,64],[38,8,19],[38,22,57],[38,60,65],[39,8,19],[39,21,21],
      [39,25,25],[39,28,66],[40,7,18],[40,21,21],[40,28,68],[41,6,18],[41,20,22],[41,24,25],[41,28,68],[42,5,17],
      [42,20,68],[43,5,17],[43,19,68],[44,4,16],[44,19,68],[45,3,10],[45,13,16],[45,18,68],[46,2,10],[46,14,15],
      [46,18,68],[47,1,10],[47,13,15],[47,17,22],[47,25,44],[47,46,62],[47,65,68],[48,1,8],[48,11,14],[48,17,22],
      [48,25,43],[48,47,61],[48,64,68],[49,1,8],[49,12,13],[49,16,20],[49,22,22],[49,25,33],[49,36,44],[49,46,62],
      [49,64,68],[50,1,8],[50,11,13],[50,15,17],[50,23,32],[50,36,68],[51,1,12],[51,15,17],[51,22,33],[51,36,68],
      [52,1,8],[52,13,68],[53,1,8],[53,11,11],[53,13,16],[53,18,19],[53,23,40],[53,42,68],[54,1,8],[54,11,13],
      [54,19,19],[54,23,40],[54,43,68],[55,2,13],[55,19,20],[55,22,40],[55,44,68],[56,1,3],[56,5,14],[56,16,39],
      [56,44,68],[57,1,5],[57,10,41],[57,44,68],[58,1,11],[58,19,68],[59,1,68],
    ].freeze].freeze,
  }.freeze
  @verified={}
  def self.clone?
    BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.apply(id,raw,role)
    spec=SPEC[id]
    return false unless spec && @verified[id] && clone? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==spec[0,2] && raw.events.is_a?(Hash) &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 && role.terrain_tags[385]==0
    occupied={}
    raw.events.each_value{|event|occupied[[event.x,event.y]]=true}
    count=0
    spec[4].each do |y,first,last|
      (first..last).each do |x|
        next if occupied[[x,y]] || raw.data[x,y,0]!=384 || raw.data[x,y,1]!=0 || raw.data[x,y,2]!=0
        raw.data[x,y,0]=385
        count+=1
      end
    end
    Paldea02.note("PALDEA_NORTE_ONE_8024_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_NORTE_ONE_8024_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkNorteOne8024QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkNorteOne8024QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_NORTE_ONE_8024_FREE_WALK_LOAD_SKIPPED",e)
      end
      result
    end
  end
  def self.bind!
    return false unless clone?
    return true if @bound
    crypto=BlueMapIDKalosStartSeal.crypto
    SPEC.each do |id,spec|
      begin
        PaldeaAndroidDisposableProfile.verify!("Data/blue-paldea-campaign-android/Map#{id}.rxdata",spec[3],crypto,2_000_000)
        @verified[id]=true
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_NORTE_ONE_8024_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_norte_one_8024_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkNorteOne8024QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkNorteOne8024QA.bind!
