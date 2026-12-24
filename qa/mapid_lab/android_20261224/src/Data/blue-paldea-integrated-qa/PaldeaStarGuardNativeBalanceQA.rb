# frozen_string_literal: true
# INACTIVE: only five ordinary exterior Star guards. No waves, chiefs, finals,
# native tutorial, gym, or other battle/quest/save behavior is changed.
module PaldeaStarGuardNativeBalanceQA
  STAR="Data/blue-paldea-integrated-qa/MapIDStarSegin.rb"
  KOFU="Data/blue-paldea-integrated-qa/KofuExactDuel.rb"
  PINS={
    STAR=>"08720bd113847be0b4cd421fcb52dda20ecd5334fe5f1dfc011675195f621522",
    KOFU=>"e20b7632842a63855a7dc41189bc1ecfd99dc16fabb2eff3022ebb82f0f29fd0",
    "Data/QA02Scripts.rxdata"=>"5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",
    "Data/PluginScripts.rxdata"=>"f26052741aae78f33ad953350d644d606f1093fdc77417c0899d84a694ec901d"
  }.freeze
  GUARD_TAG={guard_segin: :segin,guard_schedar: :schedar,guard_navi: :navi,
    guard_ruchbah: :ruchbah,guard_caph: :caph}.freeze
  KEY=:paldea_star_guard_balance_qa
  def self.note(s)
    Paldea02.note(s)
  rescue StandardError
    nil
  end
  def self.owned?
    @ready && defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end
  def self.token(tag,team)
    crew=GUARD_TAG[tag]; map=$game_map; avatar=$game_player
    return nil unless crew && map && avatar && $game_temp && $PokemonGlobal &&
      PaldeaStarfall::FRONTAGES[crew]==map.map_id &&
      PaldeaStarfallBattles::GUARDS.fetch(crew).equal?(team) &&
      PaldeaStarfall.instance_variable_get(:@busy)==true &&
      PaldeaStarfall.visible?(:guard,crew,$PokemonGlobal)
    hits=map.events.values.select do |event|
      PaldeaStarfall.owned?(:guard,crew,map,event,event.id,avatar)
    end
    return nil unless hits.size==1
    {tag:tag,crew:crew,team:team,map:map,temp:$game_temp,avatar:avatar,event:hits.first}.freeze
  rescue StandardError,ScriptError=>e
    note("PALDEA_GUARD_BALANCE_SCOPE_ERROR #{e.class}");nil
  end
  def self.signature(p)
    [p.species,p.form,p.gender,p.moves.map(&:id),p.item_id,p.ability_id,p.tera_type,p.nature,p.iv.dup,p.ev.dup]
  end
  def self.prepare(token,map_id,trainer)
    return false unless owned? && token[:map].equal?($game_map) && token[:temp].equal?($game_temp) &&
      token[:avatar].equal?($game_player) && $player && BlueCampaign.active? &&
      map_id==token[:map].map_id && trainer.is_a?(NPCTrainer) &&
      trainer.trainer_type==:PALDEA_STARFALL_QA &&
      PaldeaKofuExactDuel::STAR_NAMES.fetch(map_id,[]).include?(trainer.name) &&
      PaldeaStarfall.owned?(:guard,token[:crew],token[:map],token[:event],token[:event].id,token[:avatar])
    party=trainer.party
    owned=PaldeaStarfallBattles.instance_variable_get(:@owned)
    return false unless party.is_a?(Array) && party.size==token[:team].size &&
      owned.is_a?(Array) && owned.size==party.size &&
      party.zip(owned,token[:team]).all? do |p,entry,spec|
        p.equal?(entry[0]) && entry[1].nil? && entry[2].nil? &&
          p.species==spec[0] && p.level==spec[1] && p.form==spec[5] &&
          !$player.party.any?{|member|member.equal?(p)}
      end
    level=BlueCampaign.trainer_level(trainer,$player.party)
    return false unless level.is_a?(Integer) && level.between?(1,GameData::GrowthRate.max_level)
    before=party.map{|p|[p.level,signature(p)]}
    # This is a freshly constructed, opponent-only, ephemeral team (native()
    # sets @owned then clears it in ensure); keep Pokemon object identity for
    # Starfall's mechanics. No change to the immutable GUARDS definitions.
    party.each{|p|p.level=level;p.calc_stats;p.heal}
    unless party.zip(before).all?{|p,(_,sig)|signature(p)==sig && p.level==level &&
      p.hp==p.totalhp && p.status==:NONE && p.moves.all?{|mv|mv.pp==mv.total_pp}}
      note("PALDEA_GUARD_BALANCE_VERIFY_REFUSED");return false
    end
    note("PALDEA_GUARD_BALANCE_READY map=#{map_id} event=#{token[:event].id} tag=#{token[:tag]} level=#{level}")
    true
  rescue StandardError,ScriptError=>e
    note("PALDEA_GUARD_BALANCE_PREPARE_ERROR #{e.class}");false
  end
  module Native
    def native(tag,team,*args,**kw,&block)
      return super unless PaldeaStarGuardNativeBalanceQA.owned? && GUARD_TAG.key?(tag)
      return nil if Thread.current[KEY]
      token=PaldeaStarGuardNativeBalanceQA.token(tag,team)
      unless token
        PaldeaStarGuardNativeBalanceQA.note("PALDEA_GUARD_BALANCE_OWNER_REFUSED #{tag}");return nil
      end
      begin
        Thread.current[KEY]=token
        super
      ensure
        Thread.current[KEY]=nil
      end
    end
  end
  module KofuRun
    def run(map_id,trainer,*args,**kw,&block)
      token=Thread.current[KEY]
      return super unless token
      return nil unless PaldeaStarGuardNativeBalanceQA.prepare(token,map_id,trainer)
      # KofuExactDuel captures and validates the adjusted roster here.
      super
    end
  end
  def self.source_in_chain?(method,path)
    while method
      loc=method.source_location
      return true if loc && (loc[0]==path || File.expand_path(loc[0])==File.expand_path(path))
      method=method.super_method
    end
    false
  rescue StandardError
    false
  end
  def self.bind!(crypto)
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-" &&
      defined?(PaldeaStarfallBattles) && defined?(PaldeaStarfall) &&
      defined?(PaldeaKofuExactDuel) && defined?(BlueCampaign) && defined?(NPCTrainer) &&
      defined?(PaldeaAndroidDisposableProfile)
    return true if @ready && PaldeaStarfallBattles.singleton_class.ancestors.include?(Native) &&
      PaldeaKofuExactDuel.singleton_class.ancestors.include?(KofuRun)
    return false unless source_in_chain?(PaldeaStarfallBattles.method(:native),STAR) &&
      source_in_chain?(PaldeaKofuExactDuel.method(:run),KOFU)
    PINS.each{|path,sha|PaldeaAndroidDisposableProfile.verify!(path,sha,crypto,80_000_000)}
    PaldeaStarfallBattles.singleton_class.prepend(Native)
    PaldeaKofuExactDuel.singleton_class.prepend(KofuRun)
    @ready=true;note("PALDEA_GUARD_BALANCE_NATIVE_BOUND");true
  rescue StandardError,ScriptError=>e
    @ready=false;note("PALDEA_GUARD_BALANCE_BIND_REFUSED #{e.class}");false
  end
end
