# MapID: Tera Orb charge lifecycle (Paldea League receipt, player only).
module MapIDTeraRecharge
  def self.orb_owned?
    defined?($bag) && $bag && $bag.has?(:TERAORB)
  end
  def self.permanent?
    return false unless orb_owned? && defined?($PokemonGlobal) && $PokemonGlobal
    return false unless defined?(PaldeaVictoryRoad) && PaldeaVictoryRoad.respond_to?(:league_cleared?)
    PaldeaVictoryRoad.league_cleared?($PokemonGlobal) == true
  rescue StandardError
    false
  end
  def self.recharge!(player=$player)
    return false unless player && player.equal?($player) && !player.party.empty? && orb_owned?
    player.instance_variable_set(:@tera_charge,true)
    true
  end
  def self.consume!
    $player.tera_charged=permanent?
  end
  # Native event nurses execute the heal command. Recognize the event, not a
  # generic map heal or a blackout. Common events inherit the calling event ID.
  def self.center_event?(interpreter)
    return false unless defined?($game_map) && $game_map && interpreter
    id=interpreter.instance_variable_get(:@event_id).to_i
    event=$game_map.events[id]
    return false unless event
    name=event.name.to_s
    return true if name.match?(/nurse|enfermeir|joy|pok[eé]\s*mon\s*cent(?:er|re|ro)|centro\s*pok[eé]/i)
    raw=event.instance_variable_get(:@event)
    pages=raw && raw.respond_to?(:pages) ? raw.pages : []
    pages.any? do |page|
      page.list.any? do |cmd|
        [355,655].include?(cmd.code) && Array(cmd.parameters).any? { |v| v.to_s.match?(/\bpbSetPokemonCenter\b/) }
      end
    end
  rescue StandardError
    false
  end
  # These are actual center-service methods audited in local source. Other
  # callable heal_party uses (rivals, scientists, routes, blackouts) do not charge.
  CENTER_FILES={
    "KantoPilot.rb"=>["heal"], "RegionStart.rb"=>["heal"],
    "KalosCoumarineRail.rb"=>["heal"],
    "KalosCouriway.rb"=>["heal"], "KalosSnowbelleApproach.rb"=>["heal"],
    "KalosAnistar.rb"=>["heal"], "KalosDendemille.rb"=>["heal"],
    "KalosLaverreServices.rb"=>["heal"], "KalosLumioseNorth.rb"=>["heal"],
    "KalosGeosenge.rb"=>["heal"], "KalosReflection.rb"=>["heal"],
    "KalosCyllage.rb"=>["center"],
    "kalos-android-KalosOpeningStory.rb"=>["santalune_heal"]
  }.freeze
  module PlayerRules
    def tera_charged?
      return true if equal?($player) && MapIDTeraRecharge.permanent?
      super
    end
    # Preserve the story award and isolated battle labs; reject generic
    # true writes from switches, debug-independent battle items and triggers.
    def tera_charged=(value)
      if value && equal?($player) && @tera_charge == false && !MapIDTeraRecharge.permanent?
        permitted=caller_locations(1,12).any? do |loc|
          f=File.basename(loc.path).sub(/\A\[[^\]]+\]\s+/,"")
          (["BlueBattleLab.rb","Multiplayer.rb","MechanicsValidation.rb"].include?(f)) ||
            (f=="Story.rb" && loc.path.tr("\\","/").include?("blue-paldea-opening") && loc.lineno==1525)
        end
        return false unless permitted
      end
      super
    end
    def heal_party(*args, &block)
      frames=caller_locations(1,12)
      direct=frames.any? do |loc|
        # Compiled plugins name their source "[Plugin Name] Source.rb".
        # Require the exact audited file and method, excluding Mom/rival heals.
        file=File.basename(loc.path).sub(/\A\[[^\]]+\]\s+/,"")
        (MapIDTeraRecharge::CENTER_FILES[file] || []).include?(loc.base_label)
      end
      result=super
      MapIDTeraRecharge.recharge!(self) if direct
      result
    end
  end
  module CenterCommand
    def command_314(*args, &block)
      p=$player
      previous=p.instance_variable_get(:@tera_charge) if p
      allowed=MapIDTeraRecharge.center_event?(self) && @parameters && @parameters[0]==0
      result=super
      if p && p.equal?($player)
        p.instance_variable_set(:@tera_charge,previous)
        MapIDTeraRecharge.recharge!(p) if allowed && result != false
      end
      result
    end
  end
  module PaldeaNurse
    def heal(**kwargs)
      result=super
      if result==:healed && kwargs[:global].equal?($PokemonGlobal) &&
         kwargs[:map].equal?($game_map) && kwargs[:player].equal?($player)
        MapIDTeraRecharge.recharge!(kwargs[:player])
      end
      result
    end
  end
  # Actual Paldea outdoor counters verify successful service themselves.
  # This includes direct Pokemon#heal on each non-egg recipient, not only
  # Player#heal_party, so do not infer charge from generic healing callbacks.
  module PaldeaCenterService
    def service(**kwargs)
      p=$player
      result=super
      if result==:healed && p && p.equal?($player) &&
         kwargs[:global].equal?($PokemonGlobal) && kwargs[:party].respond_to?(:call)
        team=kwargs[:party].call
        if team.equal?(p.party) || (team.is_a?(Array) && team.map(&:object_id)==p.party.map(&:object_id))
          MapIDTeraRecharge.recharge!(p)
        end
      end
      result
    end
  end
  module FieldJoyService
    def serve(interpreter,eid,job)
      p=$player; map=$game_map
      result=super
      if job==:joy && result==:healed && p && p.equal?($player) &&
         map && map.equal?($game_map)
        MapIDTeraRecharge.recharge!(p)
      end
      result
    end
  end
  def self.install_centers!
    names=[:PaldeaFiveTownCentersQA,:PaldeaThreeCentersQA,
      :PaldeaRemainingHubsCentersQA,:PaldeaGlaseadoCenterQA]
    bound=[]
    names.each do |name|
      next unless Object.const_defined?(name)
      target=Object.const_get(name)
      next unless target.respond_to?(:service)
      c=target.singleton_class
      c.prepend(PaldeaCenterService) unless c.ancestors.include?(PaldeaCenterService)
      bound<<name
    end
    if defined?(MapIDFieldServices) && MapIDFieldServices.respond_to?(:serve)
      c=MapIDFieldServices.singleton_class
      c.prepend(FieldJoyService) unless c.ancestors.include?(FieldJoyService)
      bound<<:MapIDFieldServices
    end
    @center_services=bound.freeze
  end
  def self.center_service_count
    (@center_services || []).size
  end
  module BattleRules
    def mapid_player_tera?(i)
      @battlers[i] && pbOwnedByPlayer?(i) && !@blue_lab_battle
    end
    def pbCanTerastallize?(i)
      return false if mapid_player_tera?(i) &&
        (@mapid_player_tera_used || !$player.tera_charged? || !pbHasTeraOrb?(i))
      super
    end
    def pbTerastallize(i)
      return super unless mapid_player_tera?(i)
      b=@battlers[i]
      return if @mapid_player_tera_used || !$player.tera_charged? || !pbHasTeraOrb?(i)
      return if $game_switches[Settings::NO_TERASTALLIZE] ||
        !b.hasTera? || b.tera? || b.effects[PBEffects::SkyDrop]>=0
      side=b.idxOwnSide; owner=pbGetOwnerIndexFromBattlerIndex(i)
      return if @terastallize[side][owner]==-2
      result=super
      if b.tera?
        @mapid_player_tera_used=true
        MapIDTeraRecharge.consume!
      end
      result
    end
  end
  module RaidRules
    def can_terastal?(i)
      return false if i==0 && (@mapid_player_tera_used ||
        !MapIDTeraRecharge.orb_owned?)
      super
    end
    def tera(i)
      # Scheduler owns the three successful attacks meter and raid-local
      # one-use state. This native actor guard never reads/writes campaign
      # charge: a raid transformation cannot drain or recharge the Orb.
      return false if i==0 && !can_terastal?(i)
      result=super
      @mapid_player_tera_used=true if i==0 && result
      result
    end
  end
  module RaidActivation
    def activate_if_ready!(*args, **kwargs, &block)
      result=super
      MapIDTeraRecharge.install_raid!
      result
    end
  end
  def self.install_raid!
    if defined?(BluePaldeaTeraRaid::NativeCombat)
      c=BluePaldeaTeraRaid::NativeCombat
      c.prepend(RaidRules) unless c.ancestors.include?(RaidRules)
    end
  end
  def self.install_jewel!
    return unless defined?(ItemHandlers::CanUseInBattle)
    ItemHandlers::CanUseInBattle.add(:RADIANTTERAJEWEL,proc do |item,pokemon,battler,move,firstAction,battle,scene,showMessages|
      side=battler.idxOwnSide
      owner=battle.pbGetOwnerIndexFromBattlerIndex(battler.index)
      orb=battle.pbGetTeraOrbName(battler.index)
      if side==0 && owner==0 && !battle.instance_variable_get(:@blue_lab_battle)
        scene.pbDisplay(_INTL("O Tera Orb só pode ser recarregado no Centro Pokémon.")) if showMessages
        next false
      elsif !battle.pbHasTeraOrb?(battler.index)
        scene.pbDisplay(_INTL("You don't have a {1} to charge!",orb)) if showMessages
        next false
      elsif !firstAction
        scene.pbDisplay(_INTL("You can't use this item while issuing orders at the same time!")) if showMessages
        next false
      elsif battle.terastallize[side][owner]==-1 || (side==0 && owner==0 && $player.tera_charged?)
        scene.pbDisplay(_INTL("You don't need to recharge your {1} yet!",orb)) if showMessages
        next false
      end
      next true
    end)
  end
  # Native classes are compiled only after the preload has run on Android.
  def self.install!
    return false unless defined?(Player) && defined?(Interpreter) && defined?(Battle) &&
      Player.method_defined?(:tera_charged?) && Player.method_defined?(:tera_charged=) &&
      Player.method_defined?(:heal_party) && Interpreter.method_defined?(:command_314) &&
      Battle.method_defined?(:pbCanTerastallize?) && Battle.method_defined?(:pbTerastallize) &&
      defined?(PaldeaOpeningLosPlatos) && PaldeaOpeningLosPlatos.respond_to?(:heal) &&
      defined?(PaldeaVictoryRoad) && PaldeaVictoryRoad.respond_to?(:league_cleared?) &&
      defined?(MapIDPaldeaRaidRuntime) && MapIDPaldeaRaidRuntime.respond_to?(:activate_if_ready!)
    Player.prepend(PlayerRules) unless Player.ancestors.include?(PlayerRules)
    Interpreter.prepend(CenterCommand) unless Interpreter.ancestors.include?(CenterCommand)
    Battle.prepend(BattleRules) unless Battle.ancestors.include?(BattleRules)
    if defined?(PaldeaOpeningLosPlatos)
      c=PaldeaOpeningLosPlatos.singleton_class
      c.prepend(PaldeaNurse) unless c.ancestors.include?(PaldeaNurse)
    end
    if defined?(MapIDPaldeaRaidRuntime)
      c=MapIDPaldeaRaidRuntime.singleton_class
      c.prepend(RaidActivation) unless c.ancestors.include?(RaidActivation)
    end
    install_centers!
    install_jewel!
    install_raid!
    @installed=true
    true
  rescue StandardError => e
    warn("MAPID_TERA_RECHARGE_INSTALL_FAILED #{e.class}: #{e.message}")
    false
  end
  def self.installed?
    @installed == true
  end
  module Boot
    def note(message)
      result=super
      if message.is_a?(String) && message.start_with?("PALDEA_FASTBOOT_FINISH")
        if MapIDTeraRecharge.install!
          Paldea02.note("MAPID_TERA_RECHARGE_READY")
          Paldea02.note("MAPID_TERA_RECHARGE_REPAIR_READY centers=#{MapIDTeraRecharge.center_service_count} raid=independent")
        else
          Paldea02.note("MAPID_TERA_RECHARGE_NOT_READY")
        end
      end
      result
    end
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    c=Paldea02.singleton_class
    c.prepend(Boot) unless c.ancestors.include?(Boot)
    true
  rescue StandardError => e
    warn("MAPID_TERA_RECHARGE_BOOT_FAILED #{e.class}: #{e.message}")
    false
  end
end
