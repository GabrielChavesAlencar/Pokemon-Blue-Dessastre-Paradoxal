# frozen_string_literal: true
require_relative "alola_route01_primary_hala_event"

# Pre-festival capture demonstration. The temporary Rockruff, Grubbin and
# spare Ball are never added to the player's real party or inventory.
module BlueAlolaV01KukuiTutorial
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  SITE=[6010,47,8].freeze
  CALL="BlueAlolaV01KukuiTutorial.interact"
  DEMO=:@blue_alola_v01_kukui_demo
  GIFT=:@blue_alola_v01_kukui_tutorial_gift
  HANDLER=:blue_alola_v01_kukui_tutorial
  REWARDS={POKEBALL:10,POTION:5}.freeze
  class << self
    attr_reader :outcome

    def owned?
      m=$game_map
      e=m&.events&.[](5)
      i=pbMapInterpreter
      return false unless HA.position==SITE && [m.width,m.height]==[68,65] &&
        $game_player.direction==6 && e && i.running? && i.get_self.equal?(e) &&
        [e.id,e.x,e.y,e.name,e.character_name,e.trigger]==[5,48,8,"Alola V01: Kukui e a captura","AlolaV01KukuiKanto",0]
      e.list.map(&:code)==[355,0] && e.list.first.parameters==[CALL] && e.list.last.parameters==[]
    end

    def tell(msg); pbMessage(msg); end

    def interact
      @outcome=play
    end

    def tutorial_record(owner)
      owner.merge("key"=>"alola:usum:route_01:kukui_tutorial").freeze
    end

    def real_loan?(owner)
      owner && $bag && $bag.quantity(HALA::REWARD::STONE)==0 &&
        $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)==owner.merge("stage"=>"lent")
    end

    def gift_owned?(owner)
      expected=tutorial_record(owner)
      $PokemonGlobal.instance_variable_get(DEMO)==expected &&
        $PokemonGlobal.instance_variable_get(GIFT)==expected
    end

    def play
      return :unavailable if @active || !owned?
      owner=HALA.loan_owner
      return :unavailable unless real_loan?(owner)
      expected=tutorial_record(owner)
      gift=$PokemonGlobal.instance_variable_get(GIFT)
      demo=$PokemonGlobal.instance_variable_get(DEMO)
      return gift_owned?(owner) ? :already_granted : :unavailable if gift
      return :unavailable if $PokemonGlobal.instance_variable_get(HALA::VICTORY_FIELD)
      return :unavailable if demo && demo!=expected
      if !demo
        tell("Kukui: Olha só como o Rockruff e eu capturamos um Pokémon.")
        return :unavailable unless owned? && HALA.loan_owner==owner && real_loan?(owner) && demonstrate
        $PokemonGlobal.instance_variable_set(DEMO,expected)
      end
      commit_gift(expected)
    end

    def commit_gift(expected)
      return :unavailable unless owned? && $PokemonGlobal.instance_variable_get(DEMO)==expected
      before=REWARDS.keys.to_h { |id| [id,$bag.quantity(id)] }
      added={}
      begin
        REWARDS.each do |id,n|
          return :bag_full unless $bag.can_add?(id,n) && $bag.add(id,n)
          added[id]=n
        end
        HA.need(REWARDS.all? { |id,n| $bag.quantity(id)==before.fetch(id)+n },"Kukui gift inventory changed")
        $PokemonGlobal.instance_variable_set(GIFT,expected)
        added.clear
      ensure
        added.each { |id,n| HA.need($bag.remove(id,n),"Kukui reward rollback failed") }
        HA.need(added.empty? || REWARDS.keys.all? { |id| $bag.quantity(id)==before.fetch(id) },
          "Kukui reward rollback changed stock")
      end
      tell("Kukui: Use estas 10 Poké Bolas e 5 Poções na sua aventura!")
      :granted
    end

    def active?; @active.equal?(true); end

    def keep_fixed?(battle,args)
      active? && owned? && battle && args[2].is_a?(Array) && args[2].length==1 &&
        args[2][0].equal?(@foe) && args[4].nil? &&
        $game_temp.battle_rules["captureTutorial"].equal?(true)
    end

    def demonstrate
      return false unless $game_temp.battle_rules.empty? && $PokemonGlobal.partner.nil? &&
        !BattleCreationHelperMethods.skip_battle?
      original_bag=$bag
      party=$player.party.dup
      dex=$player.owned?(:GRUBBIN)
      @active=true
      @foe=Pokemon.new(:GRUBBIN,3)
      @rock=Pokemon.new(:ROCKRUFF,7)
      @rock.gender=0
      @battle=@callback=@decision=nil
      $player.party.replace([@rock])
      $bag=PokemonBag.new
      HA.need($bag.add(:POKEBALL,1),"tutorial bag could not hold one Ball")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","outcomevar",-1,"tutorialCapture","alwaysCapture")
      EventHandlers.add(:on_end_battle,HANDLER,proc { |decision,can_lose|
        HA.need(can_lose && decision==@decision,"tutorial did not report the native result")
        @callback=decision
      })
      raw=WildBattle.start_core(@foe)
      HA.need(raw==4 && @callback==4 && @decision==4 && $bag.quantity(:POKEBALL)==0 &&
        $player.party==[@rock] && $player.owned?(:GRUBBIN)==dex &&
        HA.position==SITE && !$game_temp.player_transferring,
        "tutorial persisted a capture, left the scene or never consumed the Ball")
      true
    ensure
      if original_bag
        $player.party.replace(party)
        $bag=original_bag
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
        @active=false
        @battle=@foe=@rock=@callback=@decision=nil
      end
    end

    def start(battle)
      HA.need(active? && battle.wildBattle? && battle.tutorialCapture &&
        battle.pbParty(0).compact==[@rock] && battle.pbParty(1).compact==[@foe] &&
        [@rock.species,@rock.level,@foe.species,@foe.level]==[:ROCKRUFF,7,:GRUBBIN,3],
        "wrong owned tutorial battle")
      @battle=battle
    end

    def finish(battle,decision)
      HA.need(@battle.equal?(battle) && battle.decision==decision && decision==4,
        "wrong native tutorial decision")
      @decision=decision
    end
  end

  module DemoScene
    def pbStartBattle(battle)
      BlueAlolaV01KukuiTutorial.start(battle)
      super
    end
    def pbCommandMenu(*); 1; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbDisplayConfirmMessage(*); false; end
    def pbItemMenu(index,first,&choice)
      target=@battle.battlers.fetch(index).pbDirectOpposing(true)
      HA.need(index==0 && first && target && choice.call(:POKEBALL,4,target.index,-1,self),
        "tutorial could not select the native Ball command")
    end
    def pbEndBattle(decision)
      BlueAlolaV01KukuiTutorial.finish(@battle,decision)
      super
    end
  end

  module Adapter
    def create_battle_scene
      scene=super
      scene.extend(DemoScene) if BlueAlolaV01KukuiTutorial.active?
      scene
    end
  end
end
BattleCreationHelperMethods.singleton_class.prepend(BlueAlolaV01KukuiTutorial::Adapter)
