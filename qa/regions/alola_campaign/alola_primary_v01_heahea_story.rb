# frozen_string_literal: true
require_relative "alola_primary_v01_mantine_crossing"

module BlueAlolaV01HeaheaStory
  M=BlueAlolaV01MantineCrossing
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  INV=BlueAlolaV01VerdantReward::INV
  FIELD=:@blue_alola_v01_heahea_story
  BOTTLE=:@blue_alola_v01_heahea_bottle
  TYPE=:ALOLA_V01_KALOS_GUEST_QA
  HOOK=:blue_alola_v01_heahea_guest
  PHASES=%w[landing beach docks appointment guest_won guest_rewarded route4].freeze
  TEAM={
    "ULTRA_SUN"=>["Dexio","Sina",[
      [:MIMEJR,0,:FILTER,[:CONFUSION,:POUND]],[:ESPEON,0,:SYNCHRONIZE,[:PSYBEAM,:QUICKATTACK]]
    ]],
    "ULTRA_MOON"=>["Sina","Dexio",[
      [:SMOOCHUM,1,:OBLIVIOUS,[:POWDERSNOW,:POUND]],[:GLACEON,1,:SNOWCLOAK,[:ICYWIND,:QUICKATTACK]]
    ]],
  }.freeze
  ROWS={
    beach_hau:[6041,[42,35],3,[10,21],[10,22],8,"Alola V01: Hau na Praia de Heahea","NPC_USUM_Hau"],
    bottle:[6041,[42,35],4,[5,20],[6,20],4,"Alola V01: Garrafa na Praia de Heahea","AlolaV01ItemBallKanto"],
    docks:[6002,[88,40],2,[13,27],[13,26],2,"Alola V01: Kukui no porto de Heahea","AlolaV01KukuiKanto"],
    appointment:[6002,[88,40],5,[14,23],[14,24],8,"Alola V01: Lillie a caminho do hotel","AlolaV01LillieKanto"],
    kalos_guest:[6002,[88,40],6,[22,16],[22,17],8,"Alola V01: Treinador de Kalos em Heahea","AlolaV01KukuiKanto"],
    guide:[6002,[88,40],8,[25,15],[25,16],8,"Alola V01: Lillie indica a Rota 4","AlolaV01LillieKanto"],
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@battle; end
    def say(line); pbMessage(line.dup); end
    def ask(name); pbConfirmMessage("#{name}: Aceita um desafio de um treinador de Kalos?"); end

    def state
      root=M.state
      return nil unless root && root["mantine"]=="sailed"
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return root.merge("heahea"=>"landing").freeze if row.nil?
      return nil unless row.is_a?(Hash) && PHASES.drop(1).include?(row["heahea"])
      row if row==root.merge("heahea"=>row["heahea"])
    end

    def visited_beach?
      st=state
      st && st["heahea"]!="landing"
    end

    def owns?(tag)
      map,dim,id,tile,stand,face,name,sprite=ROWS.fetch(tag)
      e=X.actor(map,dim,id,tile,stand,face,name)
      e && L.actor?(id,name,*tile,sprite) &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HeaheaStory.#{tag}"],[]])
    end

    def progress(tag,before,after,*lines)
      @outcome=:unavailable
      mark=state
      return unless mark && mark["heahea"]==before && owns?(tag)
      lines.each { |line| say(line) }
      return unless owns?(tag) && state==mark
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("heahea"=>after).freeze)
      @outcome=after.to_sym
    end

    def beach_hau
      progress(:beach_hau,"landing","beach","Hau: Chegamos a Akala! Vamos procurar Lillie e o professor no porto de Heahea.")
    end

    def docks
      progress(:docks,"beach","docks",
        "Kukui: Boa travessia! Lillie e eu chegamos pela marina.",
        "Olivia: Bem-vindos a Akala. Sou a Kahuna desta ilha.",
        "Mallow: Sou uma das capitãs. Caminhem para o interior quando estiverem prontos!")
    end

    def appointment
      progress(:appointment,"docks","appointment","Lillie: Vou ao hotel Tide Song. Quero visitar as Ruínas da Vida depois.")
      if @outcome==:appointment
        $game_self_switches[[6002,5,"A"]]=true
        $game_map.need_refresh=true
      end
    end

    def guide
      progress(:guide,"guest_rewarded","route4",
        "Lillie: A Rota 4 sai desta cidade. Siga até Paniola Town para as provas de Akala.")
    end

    def bottle
      @outcome=:unavailable
      mark=state
      return unless mark && owns?(:bottle) && !$PokemonGlobal.instance_variable_get(BOTTLE) &&
        !$game_self_switches[[6041,4,"A"]]
      return @outcome=:bag_full unless GameData::Item.exists?(:HEARTSCALE) && $bag.add(:HEARTSCALE,1)
      $PokemonGlobal.instance_variable_set(BOTTLE,[mark["owner"],mark["edition"],"corsola_dancer"].freeze)
      $game_self_switches[[6041,4,"A"]]=true
      $game_map.need_refresh=true
      say("Na garrafa havia uma Heart Scale. O bilhete pede que você encontre uma pessoa que gosta de dançar e de Corsola.")
      @outcome=:bottle
    end

    def register_type
      if GameData::TrainerType.exists?(TYPE)
        t=GameData::TrainerType.get(TYPE)
        return t.real_name=="Treinador de Kalos" && t.base_money==140
      end
      return false unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      GameData::TrainerType.register(id:TYPE,real_name:"Treinador de Kalos",gender:2,base_money:140,skill_level:100)
      GameData::TrainerType.exists?(TYPE)
    end

    def party(edition)
      row=TEAM[edition]
      return nil unless row
      spec=row[2]
      return nil unless spec.all? { |species,_,ability,moves| GameData::Species.exists?(species) &&
        GameData::Ability.exists?(ability) && moves.all? { |id| GameData::Move.exists?(id) } }
      spec.map do |species,gender,ability,moves|
        p=Pokemon.new(species,15)
        p.gender=gender
        p.ability=ability
        p.item=nil
        p.moves=moves.map { |id| Pokemon::Move.new(id) }
        p
      end
    end

    def kalos_guest; @outcome=fight; end
    def fight
      attached=false
      s=state
      return :unavailable unless s && owns?(:kalos_guest) && !active?
      return give_restore if s["heahea"]=="guest_won"
      return :already_won if ["guest_rewarded","route4"].include?(s["heahea"])
      return :unavailable unless s["heahea"]=="appointment" && !$player.party.empty? &&
        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      name,other,_=TEAM.fetch(s["edition"])
      return :missing_catalog unless register_type && (group=party(s["edition"]))
      return :declined unless ask(name)
      return :unavailable unless state==s && owns?(:kalos_guest)
      foe=NPCTrainer.new(name,TYPE,6)
      foe.party=group
      foe.lose_text="A prova das ilhas está fazendo você crescer!"
      @battle=true
      attached=true
      decision=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |result,can_lose| decision=result if can_lose })
      real=TrainerBattle.start_core(foe)
      A.need(real==decision && owns?(:kalos_guest) && state==s,"Heahea guest battle lost its owner or outcome")
      return :retry if real==2
      A.need(real==1,"Heahea guest requires actual victory")
      $player.heal_party
      $PokemonGlobal.instance_variable_set(FIELD,s.merge("heahea"=>"guest_won").freeze)
      say("#{other}: Deixe que eu cuide dos seus Pokémon.")
      give_restore
    ensure
      if attached
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle=false
      end
    end

    def give_restore
      s=state
      return :unavailable unless s && s["heahea"]=="guest_won" && owns?(:kalos_guest)
      return :missing_catalog unless GameData::Item.exists?(:FULLRESTORE)
      before=INV.inventory
      unless $bag.add(:FULLRESTORE,1)
        A.need(INV.inventory==before,"Heahea changed a different item on rejected Full Restore")
        say("Abra espaço na bolsa e volte para buscar seu Full Restore.")
        return :bag_full
      end
      A.need(INV.inventory==before.merge(FULLRESTORE:before.fetch(:FULLRESTORE,0)+1),"Heahea handed out another reward")
      $PokemonGlobal.instance_variable_set(FIELD,s.merge("heahea"=>"guest_rewarded").freeze)
      say("#{TEAM.fetch(s["edition"])[0]}: Leve este Full Restore para as suas próximas provas.")
      :rewarded
    end
  end
end
