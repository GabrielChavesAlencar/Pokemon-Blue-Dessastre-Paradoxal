# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_exit"

module BlueAlolaV01KukuiZDemo
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  E=BlueAlolaV01VerdantExit
  S=BlueAlolaV01School
  MAP=6011
  ID=28
  AT=[MAP,38,8].freeze
  NPC=[38,7].freeze
  NAME="Alola V01: Kukui demonstra Golpe Z"
  CALL="BlueAlolaV01KukuiZDemo.interact"
  SPRITE="AlolaV01KukuiKanto"
  KEY="alola:usum:route_02:kukui_z_demo"
  FIELD=:@blue_alola_v01_kukui_z_demo
  # The detonado verifies Rockruff's set. Spearow is a documented Route 2
  # encounter used as an adaptation; the original tutorial foe is unverified.
  FOE=:SPEAROW
  MOVE=:BREAKNECKBLITZ
  MOVES=[:TACKLE,:LEER,:SANDATTACK,:BITE].freeze

  class << self
    attr_reader :outcome
    def tell(line); pbMessage(line.dup); end
    def active?; @active.equal?(true); end
    def state
      owner=S.seal(KEY)
      release=E.state
      return nil unless owner && release && release["released"] && owner["edition"]==release["edition"]
      receipt=$PokemonGlobal.instance_variable_get(FIELD)
      return owner.merge("shown"=>false).freeze if receipt.nil?
      receipt if receipt==owner.merge("shown"=>true)
    end

    def actor?
      m=$game_map
      return false unless m && A.position==AT && [m.width,m.height]==[40,36] &&
        $game_player.direction==8 && !$PokemonGlobal.surfing
      i=pbMapInterpreter
      e=i.running? && i.get_self
      e && e.id==ID && L.actor?(ID,NAME,*NPC,SPRITE) &&
        L.exact_commands?(e.list,[355,0],[[CALL],[]])
    end

    def interact; @outcome=play; end
    def play
      current=state
      return :unavailable unless !active? && actor? && current
      if current["shown"]
        tell("Kukui: Procure a Lillie na Rota 3, por favor.")
        return :already_shown
      end
      tell("Kukui: Com um Cristal Z que combine com o tipo do golpe, você libera o Poder Z. Olha só o Rockruff!")
      return :unavailable unless actor? && state==current && demonstrate
      return :unavailable unless actor? && state==current
      tell("Kukui: Um Golpe Z por batalha. Ah, e você viu a Lillie? Procure por ela na Rota 3.")
      return :unavailable unless actor? && state==current
      $PokemonGlobal.instance_variable_set(FIELD,current.merge("shown"=>true).freeze)
      :shown
    end

    def keep_fixed?(battle,args)
      active? && actor? && battle && args[2].is_a?(Array) && args[2].length==1 && args[2][0].equal?(@foe) && args[4].nil?
    end

    def demonstrate
      return false unless $game_temp.battle_rules.empty? && $PokemonGlobal.partner.nil? &&
        !BattleCreationHelperMethods.skip_battle? && !$game_switches[Settings::NO_ZMOVE]
      return false unless GameData::Item.get(:NORMALIUMZ).is_zcrystal? &&
        GameData::Item.get(:ZRING).has_flag?("ZRing") && GameData::Move.get(MOVE).zMove?
      orig_bag=$bag
      orig_party=$player.party.dup
      orig_stats=$stats
      orig_dex=$player.pokedex
      new_stats=Marshal.load(Marshal.dump(orig_stats))
      new_dex=Marshal.load(Marshal.dump(orig_dex))
      @active=true
      @rock=Pokemon.new(:ROCKRUFF,19)
      @rock.gender=0
      @rock.item=:NORMALIUMZ
      @rock.moves.replace(MOVES.map { |id| Pokemon::Move.new(id) })
      @foe=Pokemon.new(FOE,7)
      @battle=@decision=nil
      @verified_hits=0
      @selection=nil
      $stats=new_stats
      $player.instance_variable_set(:@pokedex,new_dex)
      $player.party.replace([@rock])
      $bag=PokemonBag.new
      A.need($bag.add(:ZRING,1),"Kukui demo could not stage a disposable Z-Ring")
      setBattleRule("single","canlose","cannotrun","noexp","nomoney","outcomevar",-1)
      raw=WildBattle.start_core(@foe)
      A.need(raw==1 && @decision==1 && @verified_hits==1 && @foe.fainted? &&
        $stats.total_zmove_count==orig_stats.total_zmove_count+1 &&
        A.position==AT && !$game_temp.player_transferring,
        "Kukui demo did not prove one authentic Breakneck Blitz")
      true
    ensure
      if orig_bag
        $player.party.replace(orig_party)
        $player.instance_variable_set(:@pokedex,orig_dex)
        $stats=orig_stats
        $bag=orig_bag
        $game_temp.clear_battle_rules
        @active=false
        @battle=@rock=@foe=@decision=nil
      end
    end

    def observe(battle)
      A.need(active? && battle.wildBattle? && battle.pbParty(0).compact==[@rock] &&
        battle.pbParty(1).compact==[@foe] && @foe.level==7 && @rock.level==19 && @rock.item_id==:NORMALIUMZ,
        "Kukui demo was not isolated")
      @battle=battle
      battle.disablePokeBalls=true
      battle.extend(MoveWitness)
    end

    def selection(battle,index,move)
      A.need(active? && @battle.equal?(battle) && !@selection && index==0 &&
        move && move.id==MOVE && move.zMove?,"native move selection was not Breakneck Blitz")
      @selection=[index,move.id].freeze
    end

    def zmove(battle,user,args)
      A.need(active? && @battle.equal?(battle) && user.pokemon.equal?(@rock) &&
        args==[:ROCKRUFF,:NORMAL,MOVE] && @verified_hits.zero?,"wrong native Z-Move in Kukui demo")
      @verified_hits+=1
    end

    def finish(battle,decision)
      status=battle.zMove[0][0]
      A.need(@battle.equal?(battle) && decision==battle.decision && decision==1 &&
        @selection==[0,MOVE] && @verified_hits==1 && status==-2,
        "Kukui demo end: outcome=#{decision.inspect}, native=#{battle.decision.inspect}, " +
        "chosen=#{@selection.inspect}, Z triggers=#{@verified_hits}, ring=#{status.inspect}, " +
        "target hp=#{@foe.hp}, Z count=#{$stats.total_zmove_count}")
      @decision=decision
    end
  end

  module MoveWitness
    def pbDeluxeTriggers(user,target,trigger,*args)
      BlueAlolaV01KukuiZDemo.zmove(self,user,args) if trigger=="BeforeZMove"
      super
    end
  end

  module DemoScene
    def pbStartBattle(battle)
      BlueAlolaV01KukuiZDemo.observe(battle)
      super
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end
    def pbDisplayConfirmMessage(*); false; end
    def pbFightMenu(index,special=nil)
      A.need(index==0 && special==:zmove && @battle.pbCanZMove?(index),
        "native Z-Move unavailable in Kukui demo")
      battler=@battle.battlers[index]
      n=battler.moves.index { |m| m && m.id==:TACKLE }
      A.need(n && battler.hasCompatibleZMove?(battler.moves[n]),"Tackle cannot become a Z-Move")
      # Match the DBK ACTION button: first display the converted move slots,
      # then pass its toggle and selected index to the actual command callback.
      battler.display_zmoves
      converted=battler.moves[n]
      BlueAlolaV01KukuiZDemo.selection(@battle,index,converted)
      yield :zmove
      A.need(@battle.pbRegisteredZMove?(index) && yield(n),"native command did not register Z-Power and Tackle")
    end
    def pbEndBattle(decision)
      BlueAlolaV01KukuiZDemo.finish(@battle,decision)
      super
    end
  end

  module Adapter
    def create_battle_scene
      scene=super
      scene.extend(DemoScene) if BlueAlolaV01KukuiZDemo.active?
      scene
    end
  end
end
BattleCreationHelperMethods.singleton_class.prepend(BlueAlolaV01KukuiZDemo::Adapter)
