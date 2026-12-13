# frozen_string_literal: true
require_relative "alola_primary_v01_malie_library"

module BlueAlolaV01HokulaniBus
  P=BlueAlolaV01MalieLibrary
  W=BlueAlolaV01OwnedWild
  X=P::X
  L=P::L
  A=BlueAlolaFirstHauPrimary
  INV=BlueAlolaV01UlaulaArrival::INV
  FIELD=:@blue_alola_v01_hokulani_bus_stage
  HOOK=:blue_alola_v01_hokulani_skull
  STEEL=:STEELIUMZ
  TRAINERS={
    hound:[0,:ALOLAN_USUM_SKULL_GRUNT_MAN,[:HOUNDOUR,0,29,0,:EARLYBIRD,[:BITE,:FIREFANG,:SMOG,:ROAR],nil]],
    golbat:[1,:ALOLAN_USUM_SKULL_GRUNT_WOMAN,[:GOLBAT,0,29,1,:INNERFOCUS,[:BITE,:WINGATTACK,:CONFUSERAY,:AIRCUTTER],nil]],
  }.freeze
  PORTS={
    into_ten:[6006,[94,52],6,[0,49],[1,49],4,"Alola V01: Malie para Rota 10",[0,6019,47,25,4,0],0],
    into_city:[6019,[49,33],1,[48,25],[47,25],6,"Alola V01: Rota 10 para Malie",[0,6006,1,49,6,0],0],
    bus_up:[6019,[49,33],2,[5,4],[5,5],8,"Alola V01: Ônibus para Monte Hokulani",[0,6059,14,15,2,0],3],
    bus_top:[6059,[66,95],1,[14,14],[14,15],8,"Alola V01: Ônibus do cume para Rota 10",[0,6019,5,5,2,0],3],
    bus_lower:[6059,[66,95],2,[49,85],[49,84],2,"Alola V01: Ônibus da base para Rota 10",[0,6019,5,5,2,0],3],
  }.freeze
  ACTORS={
    hound:[6019,[49,33],3,[6,5],[6,6],8,"Alola V01: Recruta Houndour no ponto","NPC_USUM_Skull_Grunt_Man"],
    golbat:[6019,[49,33],4,[7,5],[7,6],8,"Alola V01: Recruta Golbat no ponto","NPC_USUM_Skull_Grunt_Woman"],
    kukui_bus:[6019,[49,33],5,[4,5],[4,6],8,"Alola V01: Kukui no ponto da Rota 10","AlolaV01KukuiKanto"],
    kukui_top:[6059,[66,95],3,[16,14],[16,15],8,"Alola V01: Kukui no Monte Hokulani","AlolaV01KukuiKanto"],
    molayne:[6059,[66,95],4,[20,11],[20,12],8,"Alola V01: Molayne diante do Observatório","AlolaV01KukuiKanto"],
  }.freeze

  class << self
    attr_reader :outcome,:active
    def say(line); pbMessage(line.dup); end
    def ask(prompt); pbConfirmMessage(prompt); end
    def state
      return nil unless P.studied?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..5).include?(n) && ($game_self_switches[[6019,3,"A"]]==true)==(n>=1) &&
        ($game_self_switches[[6019,4,"A"]]==true)==(n>=2)
    end
    def update(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def observatory_ready?; state==5; end

    def crossing?(key)
      *args,to,min=PORTS.fetch(key)
      n=state
      return false unless n && n>=min && !$PokemonGlobal.surfing && [6006,6019,6059].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      e=X.actor(*args)
      return false unless e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01HokulaniBus.#{key}?"],to,[],[]])
      ![:bus_up,:bus_top,:bus_lower].include?(key) || ask(key==:bus_up ? "Esperar o ônibus para o cume?" : "Voltar de ônibus à Rota 10?")
    end
    def into_ten?; crossing?(:into_ten); end
    def into_city?; crossing?(:into_city); end
    def bus_up?; crossing?(:bus_up); end
    def bus_top?; crossing?(:bus_top); end
    def bus_lower?; crossing?(:bus_lower); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HokulaniBus.#{key}"],[]])
    end

    def hound; @outcome=fight(:hound); end
    def golbat; @outcome=fight(:golbat); end
    def fight(key)
      armed=false
      n,type,row=TRAINERS.fetch(key)
      return :unavailable unless state==n && owns?(key) && !@active && !$DEBUG &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(type) && (foe=W.build(row))
      say("Recruta Skull: A gente estava só brincando com a placa do ônibus!")
      return :declined unless ask("Batalhar com o recruta?")
      trainer=NPCTrainer.new("Recruta",type,0)
      trainer.party=[foe]
      trainer.lose_text="Vamos voltar para a mansão da Equipe Skull!"
      @active=key
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      result=TrainerBattle.start_core(trainer)
      A.need(stamp==[result,true] && state==n && owns?(key),"Hokulani bus native battle owner differs")
      return :retry if result==2
      A.need(result==1,"Hokulani access needs native victory")
      $game_self_switches[[6019,ACTORS[key][2],"A"]]=true
      update(n+1)
      $game_map.need_refresh=true
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=nil
      end
    end

    def kukui_bus
      @outcome=:blocked
      n=state
      return unless n && n>=2 && owns?(:kukui_bus)
      return @outcome=:already_ready if n>=3
      say("Kukui: O ponto está livre. Interaja com a placa para pegar o ônibus até o Observatório Hokulani.")
      update(3)
      @outcome=:ready
    end
    def kukui_top
      @outcome=:blocked
      n=state
      return unless n && n>=3 && owns?(:kukui_top)
      return @outcome=:already_guided if n>=4
      say("Kukui: Este é o Monte Hokulani. Aquele outro pico é o Monte Lanakila, onde sonho montar uma Liga Pokémon.")
      say("Kukui: Procure Molayne na porta do observatório.")
      update(4)
      @outcome=:guided
    end
    def molayne
      @outcome=:blocked
      n=state
      return unless n && n>=4 && owns?(:molayne)
      return @outcome=:already_awarded if n==5
      return @outcome=:missing_catalog unless GameData::Item.exists?(STEEL) &&
        GameData::Item.get(STEEL).has_flag?("ZCrystal")
      old=INV.inventory
      unless old.fetch(STEEL,0)>0 || ($bag.can_add?(STEEL,1) && $bag.add(STEEL,1))
        A.need(INV.inventory==old,"Molayne's reward touched the wrong bag slot")
        say("Molayne: Abra espaço na bolsa e volte para pegar o Steelium Z.")
        return @outcome=:bag_full
      end
      update(5)
      say("Molayne: Tome este Steelium Z. Sophocles está no observatório preparando a prova.")
      @outcome=:awarded
    end
  end
end
