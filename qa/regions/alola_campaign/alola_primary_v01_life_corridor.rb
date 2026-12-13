# frozen_string_literal: true
require_relative "alola_primary_v01_konikoni_shop"

module BlueAlolaV01LifeCorridor
  P=BlueAlolaV01KonikoniShop
  X=P::X
  L=P::L
  A=P::A
  W=BlueAlolaV01OwnedWild
  FIELD=:@blue_alola_v01_memorial_path
  HOOK=:blue_alola_v01_memorial_trainers_end
  PLUMERIA=:ALOLA_V01_PLUMERIA_QA
  SKULL=:ALOLAN_USUM_SKULL_GRUNT_MAN
  TEAM={
    grunt:[[:RATICATE,1,24,0,:GLUTTONY,[:BITE,:HYPERFANG,:SANDATTACK,:ASSURANCE],nil]],
    plumeria:[
      [:GOLBAT,0,26,1,:INNERFOCUS,[:BITE,:WINGATTACK,:CONFUSERAY,:AIRCUTTER],nil],
      [:SALANDIT,0,27,1,:CORROSION,[:VENOSHOCK,:FLAMEBURST,:TOXIC,:SWEETSCENT],nil],
    ],
  }.freeze
  PORTS={
    into_hill:[6018,[36,28],4,[23,25],[23,24],2,"Alola V01: Rota 9 para Memorial Hill",[0,6051,1,32,6,0],0],
    into_nine:[6051,[72,37],1,[0,32],[1,32],4,"Alola V01: Memorial Hill para Rota 9",[0,6018,23,24,8,0],0],
    into_outskirts:[6051,[72,37],2,[71,29],[70,29],6,"Alola V01: Memorial Hill para Akala Outskirts",[0,6052,1,41,6,0],2],
    out_outskirts:[6052,[58,52],1,[0,41],[1,41],4,"Alola V01: Akala Outskirts para Memorial Hill",[0,6051,70,29,4,0],2],
    into_life:[6052,[58,52],2,[15,0],[15,1],8,"Alola V01: Akala Outskirts para Ruínas da Vida",[0,6053,19,47,8,0],3],
    out_life:[6053,[40,49],1,[19,48],[19,47],2,"Alola V01: Ruínas da Vida para Akala Outskirts",[0,6052,15,1,2,0],3],
  }.freeze
  ACTORS={
    aether:[6051,[72,37],3,[64,28],[64,29],8,"Alola V01: Representante Aether no Memorial","AlolaV01KukuiKanto"],
    grunt:[6051,[72,37],4,[66,28],[66,29],8,"Alola V01: Recruta Skull no Memorial","NPC_USUM_Skull_Grunt_Man"],
    plumeria:[6052,[58,52],3,[15,3],[15,4],8,"Alola V01: Plumeria em Akala Outskirts","NPC_USUM_Skull_Grunt_Woman"],
    lillie:[6053,[40,49],2,[18,26],[18,27],8,"Alola V01: Lillie nas Ruínas da Vida","AlolaV01LillieKanto"],
    olivia:[6053,[40,49],3,[19,26],[19,27],8,"Alola V01: Olivia nas Ruínas da Vida","NPC_USUM_Olivia"],
  }.freeze

  class << self
    attr_reader :outcome,:active
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end

    def state
      return nil unless P.letter_seen?
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row=0 if row.nil?
      return nil unless (0..4).include?(row) &&
        ($game_self_switches[[6051,4,"A"]]==true)==(row>=2) &&
        ($game_self_switches[[6052,3,"A"]]==true)==(row>=3)
      row
    end
    def update(n); $PokemonGlobal.instance_variable_set(FIELD,n); end

    def crossing?(key)
      *args,dest,minimum=PORTS.fetch(key)
      n=state
      return false unless n && n>=minimum && !$PokemonGlobal.surfing && [6018,6051,6052,6053].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01LifeCorridor.#{key}?"],dest,[],[]])
    end
    def into_hill?; crossing?(:into_hill); end
    def into_nine?; crossing?(:into_nine); end
    def into_outskirts?; crossing?(:into_outskirts); end
    def out_outskirts?; crossing?(:out_outskirts); end
    def into_life?; crossing?(:into_life); end
    def out_life?; crossing?(:out_life); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01LifeCorridor.#{key}"],[]])
    end

    def aether
      @outcome=:blocked
      n=state
      return unless n && owns?(:aether)
      if n>=2
        say("Representante Aether: Depois da prova de Olivia, encontre-nos no Hano Grand Resort.")
        return @outcome=:invited
      end
      say("Representante Aether: A Equipe Skull está tentando levar este Slowpoke. Você pode impedir o recruta?")
      update(1) if n==0
      @outcome=:asked
    end

    def prepare_catalog!
      return false unless GameData::TrainerType.exists?(SKULL)
      unless GameData::TrainerType.exists?(PLUMERIA)
        return false unless pbResolveBitmap("Graphics/Trainers/#{PLUMERIA}")
        GameData::TrainerType.register(id:PLUMERIA,real_name:"Administradora da Equipe Skull",gender:1,
                                      base_money:120,skill_level:100)
      end
      GameData::TrainerType.exists?(PLUMERIA)
    end

    def grunt; @outcome=fight(:grunt); end
    def plumeria; @outcome=fight(:plumeria); end

    def fight(key)
      armed=false
      n=state
      required=key==:grunt ? 1 : 2
      return :unavailable unless n==required && owns?(key) && !@active && $player.able_party.any? && !$DEBUG &&
        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless prepare_catalog!
      mons=TEAM.fetch(key).map { |r| W.build(r) }
      return :missing_catalog if mons.any?(&:nil?)
      if key==:grunt
        say("Recruta Skull: Não se meta no que não é da sua conta!")
      else
        say("Plumeria: Eu cuido dos recrutas da Equipe Skull. Vamos ver como você batalha.")
      end
      return :declined unless ask("Pronto para batalhar?")
      name,type=key==:grunt ? ["Recruta",SKULL] : ["Plumeria",PLUMERIA]
      npc=NPCTrainer.new(name,type,0)
      npc.party=mons
      npc.lose_text=key==:grunt ? "Vou deixar o Slowpoke em paz." : "Você sabe cuidar de sua equipe."
      @active=key
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(stamp==[d,true] && owns?(key) && state==n,"invalid result on path to Olivia")
      return :retry if d==2
      A.need(d==1,"Alola story access requires native victory")
      mid,_,id,*_=ACTORS.fetch(key)
      $game_self_switches[[mid,id,"A"]]=true
      update(n+1)
      $game_map.need_refresh=true
      say(key==:grunt ? "O Slowpoke está a salvo. O representante menciona o Hano Grand Resort." :
                       "Plumeria sai do caminho. As Ruínas da Vida estão à frente.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=nil
      end
    end

    def lillie
      @outcome=:blocked
      n=state
      return unless n && n>=3 && owns?(:lillie)
      return @outcome=:already_healed if n==4
      say("Lillie: As Ruínas da Vida ficam logo acima. Deixe-me cuidar da sua equipe antes de falar com Olivia.")
      $player.heal_party
      update(4)
      @outcome=:healed
    end

    def olivia
      @outcome=:blocked
      return unless state==4 && owns?(:olivia)
      if defined?(BlueAlolaV01OliviaGrandTrial)
        @outcome=BlueAlolaV01OliviaGrandTrial.meet
      else
        say("Olivia está preparando a grande prova na clareira.")
        @outcome=:awaiting_trial
      end
    end
  end
end
