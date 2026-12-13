# frozen_string_literal: true

# Shared candidate adapter: the native engine owns enemies, combat, and results.
# An explicit map-event witness is required to opt a battle out of ambient scaling.
module BlueAlolaV01OwnedWild
  HOOK=:blue_alola_v01_owned_wild_end
  MID=:blue_alola_v01_owned_wild_first_ally
  class << self
    attr_reader :tag
    def active?; !!@seed && !!@owner; end

    def valid_ally?(a)
      GameData::Species.exists?(a[:species]) && GameData::Ability.exists?(a[:ability]) &&
        a[:moves].all? { |m| GameData::Move.exists?(m) }
    end

    def build(spec)
      sp,form,level,g,ab,moves,item=spec
      return nil unless GameData::Species.exists?(sp) && GameData::Species.get_species_form(sp,form).form==form &&
        GameData::Ability.exists?(ab) && moves.all? { |m| GameData::Move.exists?(m) } &&
        (!item || GameData::Item.exists?(item))
      p=Pokemon.new(sp,level)
      p.form=form
      p.gender=g unless g==2
      p.ability=ab
      p.moves=moves.map { |m| Pokemon::Move.new(m) }
      p.item=item
      p
    end

    def sos_payload(spec)
      spec.merge(moves:spec.fetch(:moves).map { |id| Pokemon::Move.new(id) })
    end
    def play(tag,spec,owner:,aura:nil,allies:[],masked:false,adaptive_sos:false,types:nil,force_secondary_if_swapped:false,capturable:false,shiny:nil)
      armed=false
      return :unavailable unless !active? && owner.call && !$DEBUG &&
        $player.able_party.any? && !$game_temp.player_transferring && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog if adaptive_sos && (!aura || allies.length!=2)
      return :missing_catalog if types && (types.length!=2 || types.uniq.size!=2 || types.any? { |type| !GameData::Type.exists?(type) })
      p=build(spec)
      return :missing_catalog unless p && allies.length<=2 && allies.all? { |ally| valid_ally?(ally) }
      p.shiny=shiny unless shiny.nil?
      origin=$PokemonGlobal
      @tag,@seed,@owner,@spec,@allies=tag,p,owner,spec,allies
      @fixed_types=types&.dup&.freeze
      @masked=masked
      @adaptive_sos=adaptive_sos
      @force_secondary_if_swapped=force_secondary_if_swapped
      @swapped=false
      @capturable=capturable
      @seed.name="???" if @masked
      @joined=[]
      armed=true
      install!
      once=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,allow| once=[d,allow] })
      setBattleRule("single","canlose","outcomevar",-1)
      setBattleRule("cannotrun") unless @capturable
      if aura
        setBattleRule("totembattle",aura,"midbattleScript",MID)
        setBattleRule("setsospokemon",sos_payload(allies.first)) unless allies.empty?
        setBattleRule("addsospokemon",sos_payload(allies[1])) if allies.length==2
        setBattleRule(allies.empty? ? "nososbattle" : "sosbattle")
      else
        setBattleRule("nososbattle")
      end
      result=WildBattle.start_core(@seed)
      raise "scripted wild battle lost native ownership (#{tag})" unless @battle && @engaged.equal?(@battle) &&
        @decision==result && once==[result,true] && origin.equal?($PokemonGlobal) &&
        owner.call && !$game_temp.player_transferring
      return({1=>:fainted,2=>:retry,3=>:fled,4=>:caught}.fetch(result)) if @capturable
      return :retry if result==2
      raise "scripted trial reached a non-victory" unless result==1 && @battle.pbParty(1).compact.all?(&:fainted?) &&
        (allies.empty? || @adaptive_sos || @joined.first==allies.first[:species])
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @tag=@seed=@owner=@spec=@allies=@joined=@battle=@engaged=@decision=@called=@masked=@adaptive_sos=@fixed_types=@force_secondary_if_swapped=@swapped=@capturable=nil
      end
    end

    def install!
      c=BattleCreationHelperMethods.singleton_class
      c.prepend(SceneHook) unless c.ancestors.include?(SceneHook)
      Battle.prepend(MaskedRecords) unless Battle.ancestors.include?(MaskedRecords)
      Battle::Battler.prepend(AdaptiveSOS) unless Battle::Battler.ancestors.include?(AdaptiveSOS)
      Pokemon.prepend(FixedTypes) if @fixed_types && !Pokemon.ancestors.include?(FixedTypes)
      return if @installed
      MidbattleHandlers.add(:midbattle_scripts,MID,proc { |b,_i,_j,trigger|
        BlueAlolaV01OwnedWild.first_ally(b) if trigger=="RoundStartCommand_1_foe"
      })
      @installed=true
    end

    # Only the instance allocated for this one battle (including its engine copy).
    def scripted_types(mon)
      return unless @fixed_types && active? && mon.personalID==@seed.personalID &&
        mon.species==@seed.species && mon.form==@seed.form
      @fixed_types.dup
    end

    def keep_fixed?(b,args)
      return false unless active? && @owner.call && (args[4].nil? || Array(args[4]).empty?) &&
        args[2].is_a?(Array) && args[2].one? && args[2].first.equal?(@seed)
      raise "scripted wild battle initialized twice" if @battle
      @battle=b
      true
    end

    def started(b)
      p=b.pbParty(1).compact
      first=p.first
      @battle=b if @battle.nil? && !BlueCampaign.active? && first.equal?(@seed)
      raise "wrong native encounter" unless active? && @battle.equal?(b) && @engaged.nil? &&
        b.wildBattle? && p.one? && first.personalID==@seed.personalID &&
        [first.species,first.form,first.level,first.ability_id,first.moves.map(&:id),first.item_id]==
          @spec.values_at(0,1,2,4,5,6)
      raise "scripted wild battle lost its local type profile" if @fixed_types && first.types!=@fixed_types
      b.disablePokeBalls=true unless @capturable
      raise "scripted wild encounter can be fled" if !@capturable && b.canRun
      @engaged=b
    end

    def first_ally(b)
      return unless active? && @engaged.equal?(b) && !@called && !@adaptive_sos
      if @allies.empty?
        b.sosBattle=false
        return
      end
      foe=b.battlers[1]
      return unless foe && foe.canSOSCallSimple?
      @called=true
      b.pbSetSOSChain(foe)
      b.pbCallForHelpSimple(foe)
    end

    def adaptive?(b)
      @adaptive_sos && active? && @engaged.equal?(b)
    end
    def may_call?(b,foe)
      return false unless adaptive?(b) && b.sosBattle && b.decision==0 && @joined.length<2 &&
        foe.equal?(b.battlers[1]) && foe.wild? && !foe.fainted? && !foe.usingMultiTurnAttack?
      return false if b.allSameSideBattlers(foe.index).any? { |a| a && !a.equal?(foe) && !a.fainted? }
      @joined.empty? || (@swapped && @force_secondary_if_swapped) || 3*foe.hp<2*foe.totalhp
    end
    def adaptive_help(b,foe)
      return unless may_call?(b,foe)
      if @joined.empty? && 3*foe.hp<2*foe.totalhp
        @allies=@allies.reverse
        @swapped=true
        b.primarySOS,b.secondarySOS=@allies.map { |entry| sos_payload(entry) }
      end
      b.pbSetSOSChain(foe)
      b.pbCallForHelpSimple(foe)
    end
    def joined(b,i)
      e=b.battlers[i]
      want=@allies[@joined.length]
      raise "unexpected trial ally" unless @engaged.equal?(b) && want && e &&
        [e.species,e.level,e.ability_id,e.moves.map(&:id)]==want.values_at(:species,:level,:ability,:moves)
      @joined<<e.species
      b.sosBattle=false if @joined.length==@allies.length
    end

    def solo?(b); active? && @engaged.equal?(b) && @allies.empty?; end

    def skip_record?(b,actor)
      return false unless active? && @masked && actor && b.wildBattle?
      mon=actor.respond_to?(:pokemon) ? actor.pokemon : actor
      mon.respond_to?(:personalID) && mon.personalID==@seed.personalID &&
        b.pbParty(1).any? { |p| p && p.personalID==@seed.personalID }
    end

    def ended(b,v)
      raise "unowned trial result" unless @engaged.equal?(b) && @decision.nil? && b.decision==v
      @decision=v
    end
  end
  module FixedTypes
    def types
      BlueAlolaV01OwnedWild.scripted_types(self) || super
    end
  end
  module Witness
    def pbStartBattle(b); BlueAlolaV01OwnedWild.started(b); super; end
    def pbSOSJoin(i); BlueAlolaV01OwnedWild.joined(@battle,i); super; end
    def pbEndBattle(v); BlueAlolaV01OwnedWild.ended(@battle,v); super; end
  end
  module AdaptiveSOS
    def canSOSCall?
      return super unless BlueAlolaV01OwnedWild.adaptive?(@battle)
      BlueAlolaV01OwnedWild.may_call?(@battle,self)
    end
  end
  module MaskedRecords
    def pbCallForHelp(actor)
      return BlueAlolaV01OwnedWild.adaptive_help(self,actor) if BlueAlolaV01OwnedWild.adaptive?(self)
      super unless BlueAlolaV01OwnedWild.solo?(self)
    end
    def pbCallForHelpSimple(actor)
      super unless BlueAlolaV01OwnedWild.solo?(self)
    end
    def pbSetSeen(actor)
      super unless BlueAlolaV01OwnedWild.skip_record?(self,actor)
    end
    def pbSetDefeated(actor)
      super unless BlueAlolaV01OwnedWild.skip_record?(self,actor)
    end
  end
  module SceneHook
    def create_battle_scene
      s=super
      s.extend(Witness) if BlueAlolaV01OwnedWild.active?
      s
    end
  end
end
