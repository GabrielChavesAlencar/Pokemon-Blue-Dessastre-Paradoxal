# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenLevincia8005QA
  TABLES={
    8005=>[133,94,[[1,1,16],[1,19,44],[1,48,90],[2,1,7],[2,11,15],[2,20,44],[2,48,78],[2,82,90],[3,1,7],[3,12,15],[3,20,45],[3,47,50],[3,66,78],[3,82,90],[4,1,7],[4,12,15],[4,21,45],[4,47,50],[4,66,77],[4,83,84],[4,86,90],[5,1,7],[5,12,16],[5,22,29],[5,33,45],[5,47,50],[5,66,76],[5,83,83],[5,87,90],[6,1,15],[6,22,29],[6,39,45],[6,66,66],[6,69,76],[6,80,83],[6,87,90],[7,1,15],[7,22,29],[7,69,82],[7,88,90],[8,1,2],[8,7,11],[8,14,15],[8,22,29],[8,69,80],[8,89,90],[9,1,1],[9,8,11],[9,15,31],[9,66,66],[9,69,80],[9,84,85],[9,90,90],[10,1,1],[10,8,12],[10,14,20],[10,24,31],[10,53,66],[10,69,81],[10,83,85],[10,90,90],[11,1,1],[11,8,10],[11,14,21],[11,24,31],[11,59,66],[11,69,81],[11,83,85],[11,89,90],[12,1,1],[12,7,10],[12,14,21],[12,24,38],[12,59,90],[13,1,11],[13,13,38],[13,59,67],[13,71,90],[14,1,38],[14,47,51],[14,59,67],[14,72,90],[15,1,9],[15,13,26],[15,39,45],[15,47,51],[15,59,67],[15,72,90],[16,1,9],[16,13,20],[16,22,26],[16,39,45],[16,47,51],[16,59,67],[16,72,83],[17,1,7],[17,13,19],[17,23,26],[17,39,45],[17,47,51],[17,59,73],[18,1,7],[18,11,18],[18,23,26],[18,39,45],[18,47,48],[18,59,67],[19,1,8],[19,10,18],[19,23,26],[19,45,45],[19,47,48],[19,56,62],[20,1,4],[20,7,8],[20,10,19],[20,23,26],[20,45,45],[20,47,48],[20,56,59],[21,1,3],[21,7,11],[21,14,20],[21,26,26],[21,45,45],[21,47,48],[21,56,59],[22,1,1],[22,7,11],[22,15,17],[22,26,26],[22,45,45],[22,47,48],[22,56,59],[23,4,4],[23,7,11],[23,24,26],[23,45,45],[23,47,48],[23,56,59],[24,1,1],[24,4,11],[24,22,38],[24,45,45],[24,47,48],[24,56,58],[25,1,1],[25,3,7],[25,20,25],[25,30,38],[25,45,45],[25,47,57],[26,1,4],[26,18,23],[26,31,38],[26,47,56],[27,15,20],[27,32,38],[27,47,55],[28,13,18],[28,34,38],[28,47,54],[29,8,16],[29,37,38],[29,47,51],[30,1,14],[30,47,47],[31,1,11],[32,1,4],[44,8,10],[45,8,11],[46,1,3],[46,5,5],[46,8,12],[47,1,3],[47,5,5],[47,10,13],[48,1,5],[48,10,13],[49,1,5],[49,10,14],[50,1,2],[50,10,14],[51,1,2],[51,10,10],[51,14,14],[52,1,2],[52,10,10],[52,14,14],[52,53,53],[53,1,2],[53,7,11],[54,1,11],[55,1,3],[55,5,12],[56,1,2],[56,6,12],[57,1,1],[57,6,15],[57,19,26],[57,55,55],[58,1,1],[58,6,18],[58,55,56],[59,1,2],[59,6,15],[59,20,26],[59,55,55],[60,3,11],[60,17,18],[60,25,26],[61,13,16],[61,25,26],[62,3,16],[62,25,26],[63,1,15],[63,25,26],[64,1,15],[64,25,26],[65,1,15],[65,25,26],[66,1,1],[66,3,15],[66,26,26],[67,3,14],[68,4,14],[69,4,14],[70,1,14],[71,1,14],[72,1,13],[73,1,13],[74,1,13],[75,1,13],[76,1,12],[76,40,44],[77,1,10],[77,35,45],[78,1,8],[78,34,38],[78,40,45],[79,1,6],[79,34,34],[79,41,46],[80,1,4],[80,33,33],[80,38,38],[80,41,43],[80,46,46],[81,1,2],[81,32,33],[81,38,38],[81,42,43],[82,32,33],[82,38,39],[83,31,39],[84,25,26],[84,31,33],[84,36,37],[84,42,43],[85,23,26],[85,30,32],[85,41,45],[86,21,26],[86,30,32],[86,41,44],[87,19,26],[87,30,32],[87,41,44],[88,16,26],[88,30,31],[88,36,37],[88,40,43],[89,14,26],[89,30,30],[89,35,43],[90,11,26],[90,30,30],[90,35,42],[91,9,26],[91,30,30],[91,35,42],[92,6,26],[92,30,42]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8005.rxdata"=>"8ad8b7a2887be83b32427438e86c86d9a4a8f75f5dd8b746f35134787a0f9201",
    "Data/blue-paldea-campaign-android/Role8005.rxdata"=>"54932afa32a4af3018c93e03b09a5b98f2557e7445eebcf41b8ed09a1b1aa09c",
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  def self.patch(mid,raw,role,live=nil)
    row=TABLES[mid]
    return false unless @enabled && row && owned? && PaldeaIntegrated.approved?(mid)
    unless raw.is_a?(RPG::Map) && [raw.width,raw.height]==row.take(2) && raw.events.is_a?(Hash) &&
      role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0 &&
      role.priorities[384]==0 && role.priorities[385]==0
      Paldea02.note("OPEN_GROUND_LEVINCIA_8005_REFUSED map=#{mid} geometry_or_role")
      return false
    end
    excluded={}
    raw.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    if live
      live.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    end
    w,h,spans=row
    table=raw.data
    change=[]
    spans.each do |y,left,right|
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<91 && right<w-1 && (y<31 || y>48 || right<30 || left>57) && (y<26 || y>30 || right<39 || left>46)
      (left..right).each do |x|
        # Preserve NPC occupancy, entrance tiles, overlays and every non-384 tile.
        next if excluded[[x,y]]
        next unless table[x,y,0]==384 && table[x,y,1]==0 && table[x,y,2]==0
        change << [x,y]
      end
    end
    finished=[]
    begin
      change.each do |x,y|
        table[x,y,0]=385
        finished << [x,y]
      end
    rescue StandardError
      finished.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_LEVINCIA_8005 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_LEVINCIA_8005_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenLevincia8005QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenLevincia8005QA::TABLES.key?(live.map_id)
          PaldeaOpenLevincia8005QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      ret
    end
  end

  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    VERIFIED.each{|file,pin| PaldeaAndroidDisposableProfile.verify!(file,pin,crypto,4_000_000)}
    @enabled=true
    EventHandlers.add(:on_game_map_setup,:paldea_open_levincia_8005_qa,
      proc{|id,raw,role| PaldeaOpenLevincia8005QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_LEVINCIA_8005_READY maps=8005")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_LEVINCIA_8005_DISABLED",e)
    false
  end
end
PaldeaOpenLevincia8005QA.bind!
