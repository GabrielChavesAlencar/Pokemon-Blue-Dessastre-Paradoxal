# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenMedali8009QA
  TABLES={
    8009=>[196,58,[[12,48,54],[13,47,55],[14,46,55],[15,46,55],[16,41,41],[16,46,55],[17,38,41],[17,46,55],[18,38,55],[19,38,55],[20,38,55],[21,42,55],[22,48,55],[23,48,55],[24,48,55],[25,48,55],[26,48,52],[26,55,55],[27,44,51],[27,55,55],[28,46,51],[28,55,55],[29,46,51],[29,55,55],[30,1,5],[30,46,55],[31,1,8],[31,46,55],[32,1,11],[32,46,55],[33,1,9],[33,46,55],[34,1,8],[34,16,21],[34,46,52],[34,55,55],[35,1,8],[35,16,21],[35,46,51],[36,4,8],[36,15,21],[36,47,51],[37,4,9],[37,13,21],[37,47,51],[38,4,21],[38,47,51],[39,4,25],[39,47,55],[40,1,6],[40,8,19],[40,23,25],[40,46,55],[41,1,5],[41,9,19],[41,24,27],[41,46,55],[42,1,5],[42,9,19],[42,24,27],[42,46,55],[43,1,4],[43,10,19],[43,24,28],[43,41,53],[44,1,5],[44,10,20],[44,25,28],[44,34,47],[44,51,52],[45,1,5],[45,10,20],[45,25,28],[45,35,43],[45,46,47],[46,1,5],[46,10,20],[46,27,28],[46,35,43],[46,46,47],[47,1,5],[47,10,22],[47,27,27],[47,35,43],[47,46,47],[48,1,22],[48,27,27],[48,31,43],[48,46,46],[49,1,22],[49,27,27],[49,31,45],[50,4,27],[50,30,42],[51,11,27],[51,30,42],[52,15,15],[52,18,26],[52,30,30],[52,32,34],[52,37,41],[53,19,25],[53,29,29],[53,32,33],[53,37,40],[54,19,23],[54,29,33],[54,37,40],[55,28,40],[56,27,41]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-campaign-android/Map8009.rxdata"=>"bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521",
    "Data/blue-paldea-campaign-android/Role8009.rxdata"=>"5a2f2c584c50938026eb415ea09a3b9ad2e10c2e19a0c5f887dd3649788510e5",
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
      Paldea02.note("OPEN_GROUND_MEDALI_8009_REFUSED map=#{mid} geometry_or_role")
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
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<56 && right<w-1 && (y<29 || y>42 || right<28 || left>45)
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
    Paldea02.note("OPEN_GROUND_MEDALI_8009 #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_MEDALI_8009_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenMedali8009QA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenMedali8009QA::TABLES.key?(live.map_id)
          PaldeaOpenMedali8009QA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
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
    EventHandlers.add(:on_game_map_setup,:paldea_open_medali_8009_qa,
      proc{|id,raw,role| PaldeaOpenMedali8009QA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_MEDALI_8009_READY maps=8009")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_MEDALI_8009_DISABLED",e)
    false
  end
end
PaldeaOpenMedali8009QA.bind!
