# frozen_string_literal: true
# Paldea QA: two audited exterior maps, no change to the art or to native water.
module PaldeaFreeWalkRuchbah8026QA
  SPEC={
    8026=>[48,43,456,"ffc76ce0a127e451b291e1c5ecd2d89b9b980e58f25087ce2cee018cd87e8117",[
      [6,20,23],[6,29,29],[7,17,18],[7,20,23],[7,27,32],[8,13,14],[8,16,18],[8,21,21],[8,29,33],[9,12,21],
      [9,29,36],[10,10,19],[10,21,21],[10,29,38],[11,8,19],[11,21,24],[11,26,39],[12,7,24],[12,28,39],[13,6,20],
      [13,23,24],[13,26,26],[13,28,40],[14,6,17],[14,19,19],[14,21,21],[14,23,28],[14,32,41],[15,5,16],[15,20,21],
      [15,25,30],[15,33,36],[15,39,39],[16,2,11],[16,14,16],[16,20,20],[16,23,23],[16,27,27],[16,29,36],[16,42,43],
      [17,1,10],[17,14,25],[17,28,29],[17,32,36],[17,42,45],[18,1,11],[18,14,23],[18,26,27],[18,31,31],[18,34,46],
      [19,1,4],[19,14,26],[19,30,31],[19,34,43],[20,1,2],[20,15,21],[20,28,39],[21,16,21],[21,25,34],[22,17,22],
      [22,24,34],[23,17,32],[24,17,30],[25,17,20],[25,23,25],[25,28,29],[26,16,17],[26,19,20],[26,23,25],[27,15,16],
      [27,20,20],[27,23,24],[28,15,16],[28,21,27],[29,23,23],[29,25,25],[35,27,27],[36,25,25],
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
    Paldea02.note("PALDEA_RUCHBAH_8026_FREE_WALK map=#{id} land=#{count} expected=#{spec[2]}") if count>0
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_RUCHBAH_8026_FREE_WALK_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      begin
        if $map_factory.is_a?(PokemonMapFactory)
          $map_factory.maps.each do |live|
            next unless live.is_a?(Game_Map) && PaldeaFreeWalkRuchbah8026QA::SPEC.key?(live.map_id)
            PaldeaFreeWalkRuchbah8026QA.apply(live.map_id,live.instance_variable_get(:@map),live)
          end
        end
      rescue StandardError,ScriptError=>e
        Paldea02.fail_at("PALDEA_RUCHBAH_8026_FREE_WALK_LOAD_SKIPPED",e)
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
        Paldea02.fail_at("PALDEA_RUCHBAH_8026_FREE_WALK_BASE_SKIPPED_#{id}",e)
      end
    end
    return false if @verified.empty?
    EventHandlers.add(:on_game_map_setup,:paldea_qa_ruchbah_8026_free_walk,
      proc{|id,map,tileset| PaldeaFreeWalkRuchbah8026QA.apply(id,map,tileset)})
    Game.singleton_class.prepend(LoadCached) unless Game.singleton_class.ancestors.include?(LoadCached)
    @bound=true
  end
end
PaldeaFreeWalkRuchbah8026QA.bind!
