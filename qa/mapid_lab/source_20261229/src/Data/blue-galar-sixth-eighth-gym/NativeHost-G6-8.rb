# Native adapter only; explicitly mount after geometry and full validation.
# Existing Galar v1 through G5 untouched. No side effects on require.
module MapIDGalarSixthEighthGyms
  class NativeHost
    WEATHER_ABILITIES={"Sebastian"=>{"PELIPPER"=>:DRIZZLE},"Camilla"=>{"NINETALES"=>:DROUGHT},"Aria"=>{"ABOMASNOW"=>:SNOWWARNING},"Raihan"=>{"GIGALITH"=>:SANDSTREAM,"FLYGON"=>:LEVITATE,"SANDACONDA"=>:SANDSPIT,"DURALUDON"=>:HEAVYMETAL}}.freeze
    def initialize(retry_target:, validate_water:, refresh:, travel_check:, detector:, maze_clear:, preferred_format:, music:, badge6:, champion_milestone:)
      @validate_water,@refresh,@travel_check,@detector,@maze_clear,@preferred_format,@music,@badge6=validate_water,refresh,travel_check,detector,maze_clear,preferred_format,music,badge6
      @champion_milestone=champion_milestone
      @retry_target=retry_target
    end
    def context?; MapIDGalarFifthGym.ready? && MapIDGalarFifthGym.context? && $PokemonGlobal && $player;end
    def g5_complete?; MapIDGalarFifthGym.complete?;end
    def owner; $player.id;end
    def variant; MapIDGalarFifthGym.variant;end
    def starter
      s=$PokemonGlobal.instance_variable_get(MapIDNativeRegions::G_STATE)
      s && s[:starter] && s[:starter][:species].to_s
    end
    def current_region; context? ? "GALAR" : nil;end
    def map_id; $game_map.map_id;end
    def player_xy; [$game_player.x,$game_player.y];end
    def state_get(key);$PokemonGlobal.instance_variable_get(key);end
    def state_set(key,val);$PokemonGlobal.instance_variable_set(key,val);end
    def ref_badge(b);b=="ROCK_ICE" ? @badge6 : b;end
    def regional_badge?(b); !!(context? && BlueRegions.local_achievements($PokemonGlobal.blue_regions,"GALAR").include?(ref_badge(b)));end
    def grant_regional_badge(b,key)
      return false unless context? && g5_complete?
      id=ref_badge(b)
      return false unless BlueRegions.info("GALAR")["milestones"].include?(id)
      BlueRegions.award($PokemonGlobal.blue_regions,"GALAR",id)==true
    end
    def champion?
      !!(@champion_milestone && defined?(MapIDGalarFinale) && MapIDGalarFinale.respond_to?(:complete?) && MapIDGalarFinale.complete?(:local_title) && regional_badge?(@champion_milestone))
    end
    def party_ready?(n);$player.able_pokemon_count>=n;end
    def double_party_feedback;pbMessage(_INTL("Você precisa de pelo menos dois Pokémon aptos para esta batalha em dupla."));end
    def has_land_bike?; $bag.has?(:BICYCLE);end
    def active_water_tile?(map,tile);@validate_water.call(map,tile)==true;end
    def in_battle_or_transfer?; !$game_temp || $game_temp.in_battle || $game_temp.player_transferring;end
    def interpreter_event_id(i);i.instance_variable_get(:@event_id);end
    def contact?(i,a);MapIDGalarFirstGym.contact(i,a["map"],a["eid"],a["xy"],"Galar G6-8 #{a['key']}");end
    def scene(text,key);pbMessage(text);true;end
    def today;Time.now.strftime("%Y-%m-%d");end
    def give_item_once(item,key)
      return false unless GameData::Item.exists?(item)
      (key.end_with?(":tm") && $bag.has?(item)) || pbReceiveItem(item)==true
    end
    def transfer_validated(target)
      return false unless @travel_check.call(target)==true
      pbFadeOutIn{BlueRegionTravel.move_to(target)}
      $game_map.map_id==target[0]
    end
    def refresh_events;@refresh.call;end
    def detector_feedback(near,weather,variant);@detector.call(near,weather,variant);end
    def maze_clear(n);@maze_clear.call(n);end
    def build_foe(row)
      type=row.fetch("trainer_type").to_sym
      raise "trainer type absent #{type}" unless GameData::TrainerType.exists?(type)
      t=NPCTrainer.new(row.fetch("name"),type)
      t.instance_variable_set(:@mapid_galar_campaign_6_8, true)
      level=BlueCampaign.wild_level($player.party)
      raise "45 percent level missing" unless level && level>=1
      row.fetch("party").each do |m|
        sp=m.fetch("species_symbol").to_sym
        raise "species absent #{sp}" unless GameData::Species.exists?(sp)
        # G1-G5 scale is retained; reference level is still kept in catalog.
        data=GameData::Species.get(sp)
        pk=Pokemon.new(data.species,level,t)
        pk.forced_form=data.form if data.form!=0 && defined?(MultipleForms) && MultipleForms.hasFunction?(data.species,"getForm")
        pk.form_simple=data.form
        raise "native form/type mismatch #{sp} got #{pk.species_data.id}" unless pk.species_data.id==sp && pk.form_simple==data.form && pk.species_data.types==data.types
        ability=(WEATHER_ABILITIES[row["name"]]||{})[m["species"]]
        if ability
          raise "missing weather ability #{ability}" unless GameData::Ability.exists?(ability) && pk.respond_to?(:ability=)
          pk.ability=ability
          actual=pk.respond_to?(:ability_id) ? pk.ability_id : pk.ability&.id
          raise "weather ability mismatch #{ability}" unless actual==ability
        end
        pk.moves=m.fetch("moves").map{|id|Pokemon::Move.new(id.to_sym)}
        pk.item=m["held_item"].to_sym if m["held_item"]
        pk.gender=0 if m["gender"]=="male"
        pk.gender=1 if m["gender"]=="female"
        pk.calc_stats
        pk.heal
        t.party<<pk
      end
      t
    end
    def reception_battle?
      return false unless context? && @reception_battle && $game_map
      {6=>[7129,7130,7131,7132],7=>[7009],8=>[7119,7134]}.fetch(@reception_battle,[]).include?($game_map.map_id)
    end
    def native_battle(rows,opts)
      return 0 unless context? && g5_complete? && !in_battle_or_transfer?
      foes=rows.map{|r|build_foe(r)}
      format=opts[:format]
      format=@preferred_format.call(foes) if format=="preferred"
      format="single" unless format=="double"
      return 0 if format=="double" && !party_ready?(2)
      if opts[:gigantamax]
        raise "wrong venue" unless opts[:dynamax] && opts[:venue]==:gym
        foes.last.party.last.gmax_factor=true
      end
      # Only actual stadium gyms six/eight marked by explicit mount. Piers not marked.
      # TrainerBattle.start_core returns actual decision integer, per G3.
      setBattleRule(format,"nopartner","canLose","outcome",-1)
      @music.call(rows,opts)
      MapIDGalarG6Native.clear_detector_hud if defined?(MapIDGalarG6Native) && MapIDGalarG6Native.respond_to?(:clear_detector_hud)
      @reception_battle=opts[:retry_kind] if opts[:retry_kind]
      result=TrainerBattle.start_core(*foes)
      if result!=1 && @reception_battle
        target=@retry_target.call(@reception_battle)
        $player.party.each{|m|m.heal}
        transfer_validated(target) if target
      end
      result
    ensure
      @reception_battle=nil
      $game_temp.clear_battle_rules if $game_temp && $game_temp.respond_to?(:clear_battle_rules)
    end
  end
  module ScopedLevels
    def owns_galar_6_8?(t);t && t.instance_variable_get(:@mapid_galar_campaign_6_8)==true && MapIDGalarFifthGym.context?;end
    def boss?(trainer);return true if owns_galar_6_8?(trainer);super;end
    def trainer_level(trainer,party=$player.party);return wild_level(party) if owns_galar_6_8?(trainer);super;end
    def expand_master_teams(trainers,level);return trainers if !trainers.empty? && trainers.all?{|t|owns_galar_6_8?(t)};super;end
  end
  module ScopedStoryBosses
    def regional_first_boss?(trainers)
      list=Array(trainers)
      return true if MapIDGalarFifthGym.context? && !list.empty? && list.all?{|t|t.instance_variable_get(:@mapid_galar_campaign_6_8)==true}
      super
    end
  end
  module ReceptionBlackoutScope
    def prepare(battle)
      return if MapIDGalarSixthEighthGyms.reception_battle?
      super
    end
  end
  def self.reception_battle?;!!(@native_host && @native_host.reception_battle?);end
  def self.prepare_rewards_explicit!
    created=[]
    donor=GameData::Item.try_get(:TM01)
    raise "TM donor unavailable" unless donor
    [[:GALAR_TM48_ROCKTOMB,:ROCKTOMB,48],[:GALAR_TM27_ICYWIND,:ICYWIND,27],[:GALAR_TM85_SNARL,:SNARL,85],[:GALAR_TM99_BREAKINGSWIPE,:BREAKINGSWIPE,99]].each do |id,move,num|
      raise "TM move missing #{move}" unless GameData::Move.exists?(move)
      if GameData::Item.exists?(id)
        raise "Galar TM conflict #{id}" unless GameData::Item.get(id).move==move
        next
      end
      GameData::Item.register(id:id,real_name:"MT#{num} (Galar)",real_name_plural:"MT#{num} (Galar)",real_description:"Ensina #{GameData::Move.get(move).name}.",pocket:donor.pocket,field_use:3,move:move,price:0,sell_price:0,consumable:false,flags:["GalarGym6_8"])
      created<<id
    end
    true
  rescue StandardError,ScriptError
    created.each{|id|GameData::Item::DATA.delete(id)}
    raise
  end
  def self.mount_explicit!(host,spec,catalog,mount)
    raise "Galar G5 prerequisite" unless MapIDGalarFifthGym.ready? && MapIDGalarDynamax.ready?
    raise "G6-8 TM aliases missing" unless [:GALAR_TM48_ROCKTOMB,:GALAR_TM27_ICYWIND,:GALAR_TM85_SNARL,:GALAR_TM99_BREAKINGSWIPE].all?{|i|GameData::Item.exists?(i)}
    raise "No G6-8 placements" if mount.fetch("actors").empty?
    # Native contact/masks/hooks must already be provided by integrator. We do not install map loader.
    @campaign=Campaign.new(host,spec,catalog,mount)
    @native_host=host
    [7131,7132,7134].each{|id|raise "gym venue #{id}" unless MapIDGalarDynamax.mark_venue(id,:gym)}
    BlueCampaign.singleton_class.prepend(ScopedLevels)
    BlueStory.singleton_class.prepend(ScopedStoryBosses)
    PaldeaBlackoutTravelQA.singleton_class.prepend(ReceptionBlackoutScope) if defined?(PaldeaBlackoutTravelQA)
    true
  end
  def self.inject(map,id)
    return false unless @campaign && MapIDGalarFifthGym.context? && !map.instance_variable_get(:@blue_lab_terrain_probe)
    @campaign.actors.each_value do |a|
      next unless a["map"]==id && @campaign.actor_visible?(a["key"])
      sprite=File.file?("Graphics/Characters/#{a['sprite']}.png") ? a["sprite"] : a["fallback"]
      raise "sprite fallback unavailable" unless sprite && File.file?("Graphics/Characters/#{sprite}.png")
      name="Galar G6-8 #{a['key']}"
      old=map.events[a["eid"]]
      if old
        raise "actor conflict #{id}/#{a['eid']}" unless old.name==name && [old.x,old.y]==a["xy"]
        next
      end
      raise "actor position conflict #{id}/#{a['eid']}" unless MapIDGalarFirstGym.event(map,id,a["eid"],a["xy"],name,"MapIDGalarSixthEighthGyms.interact(self)",sprite,a["trigger"])
    end
    true
  end
  def self.interact(i);@campaign ? @campaign.interact(i) : false;end
  def self.record_native_arrival;@campaign ? @campaign.record_native_arrival : false;end
  def self.step;@campaign ? @campaign.step : false;end
  def self.gate?(key);@campaign ? @campaign.gate?(key) : false;end
  def self.dragon_badge?;!!(@campaign && @campaign.dragon_badge?);end
  def self.complete?;!!(@campaign && @campaign.complete?);end
  def self.water_mode?;!!(@campaign && @campaign.water_mode?);end
  def self.ride_water?(map,terrain);!!(@campaign && @campaign.ride_water?(map,terrain));end
end

