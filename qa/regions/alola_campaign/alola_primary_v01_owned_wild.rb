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

    def play(tag,spec,owner:,aura:nil,allies:[])
      armed=false
      return :unavailable unless !active? && owner.call && !$DEBUG &&
        $player.able_party.any? && !$game_temp.player_transferring && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      p=build(spec)
      return :missing_catalog unless p && allies.length<=2 && allies.all? { |ally| valid_ally?(ally) }
      origin=$PokemonGlobal
      @tag,@seed,@owner,@spec,@allies=tag,p,owner,spec,allies
      @joined=[]
      armed=true
      install!
      once=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,allow| once=[d,allow] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      if aura && allies.any?
        setBattleRule("sosbattle","totembattle",aura,"setsospokemon",allies.first,"midbattleScript",MID)
        setBattleRule("addsospokemon",allies[1]) if allies.length==2
      else
        setBattleRule("nososbattle")
      end
      result=WildBattle.start_core(@seed)
      raise "scripted wild battle lost native ownership (#{tag})" unless @battle && @engaged.equal?(@battle) &&
        @decision==result && once==[result,true] && origin.equal?($PokemonGlobal) &&
        owner.call && !$game_temp.player_transferring
      return :retry if result==2
      raise "scripted trial reached a non-victory" unless result==1 && @battle.pbParty(1).compact.all?(&:fainted?) &&
        (allies.empty? || @joined.first==allies.first[:species])
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @tag=@seed=@owner=@spec=@allies=@joined=@battle=@engaged=@decision=@called=nil
      end
    end

    def install!
      c=BattleCreationHelperMethods.singleton_class
      c.prepend(SceneHook) unless c.ancestors.include?(SceneHook)
      return if @installed
      MidbattleHandlers.add(:midbattle_scripts,MID,proc { |b,_i,_j,trigger|
        BlueAlolaV01OwnedWild.first_ally(b) if trigger=="RoundStartCommand_1_foe"
      })
      @installed=true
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
      b.disablePokeBalls=true
      raise "scripted wild encounter can be fled" if b.canRun
      @engaged=b
    end

    def first_ally(b)
      return unless active? && @engaged.equal?(b) && @allies.any? && !@called
      foe=b.battlers[1]
      return unless foe && foe.canSOSCallSimple?
      @called=true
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

    def ended(b,v)
      raise "unowned trial result" unless @engaged.equal?(b) && @decision.nil? && b.decision==v
      @decision=v
    end
  end
  module Witness
    def pbStartBattle(b); BlueAlolaV01OwnedWild.started(b); super; end
    def pbSOSJoin(i); BlueAlolaV01OwnedWild.joined(@battle,i); super; end
    def pbEndBattle(v); BlueAlolaV01OwnedWild.ended(@battle,v); super; end
  end
  module SceneHook
    def create_battle_scene
      s=super
      s.extend(Witness) if BlueAlolaV01OwnedWild.active?
      s
    end
  end
end
