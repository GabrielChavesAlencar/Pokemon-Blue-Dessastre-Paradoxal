# frozen_string_literal: true
# Battle adapter for the approved Hau'oli Malasada approach.
require_relative "alola_primary_v01_hauoli_commercial"

module BlueAlolaV01HauoliBattles
  Q=BlueAlolaV01HauoliCommercial
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  S=BlueAlolaV01School
  KEY="alola:usum:hauoli:malasada_battles"
  FIELD=:@blue_alola_v01_hauoli_malasada_battles
  HANDLER=:blue_alola_v01_hauoli_malasada
  GRUNT=:ALOLAN_USUM_SKULL_GRUNT_MAN
  CAPTAIN=:ALOLA_V01_ILIMA_QA
  CALL="BlueAlolaV01HauoliBattles.interact"
  K="AlolaV01KukuiKanto"
  COUNTER={"ROWLET"=>:EMBER,"LITTEN"=>:WATERGUN,"POPPLIO"=>:LEAFAGE}.freeze
  VICTORIES=%w[grunt ilima].freeze
  ROWS={
    9=>["Recruta da Team Skull",30,22,30,23,"AlolaV01SkullGrunt",:grunt],
    10=>["Capitão Ilima",32,22,32,23,K,:ilima]
  }.transform_values(&:freeze).freeze

  class << self
    attr_reader :outcome,:role
    def say(line); pbMessage(line); end
    def ask(name); pbConfirmMessage("#{name}: Está pronto para a batalha?"); end
    def active?; !@role.nil?; end

    def state
      c=Q.state
      k=S.seal(KEY)
      return nil unless c && c.fetch("cues")==Q::FLOW && k
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return k.merge("wins"=>[].freeze,"healed"=>false).freeze if r.nil?
      return nil unless r.is_a?(Hash) && r.size==6 && r.slice("owner","edition","starter","key")==k
      wins=r["wins"]
      return nil unless wins.is_a?(Array) && wins==VICTORIES.first(wins.length) &&
        (r["healed"]==false || (r["healed"]==true && wins.include?("grunt"))) &&
        (!wins.include?("ilima") || r["healed"])
      r
    end

    def owned_actor?(event,row)
      name,x,y,sx,sy,sprite,_=row
      A.position==[6001,sx,sy] && $game_player.direction==8 &&
        L.actor?(event.id,"Alola V01: "+name,x,y,sprite) &&
        L.exact_commands?(event.list,[355,0],[[CALL],[]])
    end

    def interact
      @outcome=play
    end

    def install_captain_type!
      return GameData::TrainerType.get(CAPTAIN).real_name=="Capitão" if GameData::TrainerType.exists?(CAPTAIN)
      return false unless pbResolveBitmap("Graphics/Trainers/#{CAPTAIN}")
      GameData::TrainerType.register({id:CAPTAIN,real_name:"Capitão",gender:0,base_money:120,skill_level:100})
      GameData::TrainerType.exists?(CAPTAIN)
    end

    def authored_team(job,starter)
      if job==:grunt
        set=[[:ZUBAT,9,nil,nil]]
      else
        move=COUNTER[starter]
        return nil unless move
        set=[[:YUNGOOS,10,:STAKEOUT,[:TACKLE,:PURSUIT,:LEER]],
             [:SMEARGLE,11,:TECHNICIAN,[move,:TACKLE]]]
      end
      return nil unless set.all? { |species,_,ability,moves| GameData::Species.exists?(species) &&
        (!ability || GameData::Ability.exists?(ability)) && (!moves || moves.all? { |m| GameData::Move.exists?(m) }) }
      set.map do |species,level,ability,moves|
        m=Pokemon.new(species,level)
        m.gender=0
        m.ability=ability if ability
        m.moves=moves.map { |a| Pokemon::Move.new(a) } if moves
        m
      end
    end

    def play
      here=false
      return :unavailable if active? || $game_map.map_id!=6001 || [$game_map.width,$game_map.height]!=[86,51] ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      i=pbMapInterpreter
      e=i.running? && i.get_self
      row=e && ROWS[e.id]
      st=state
      return :unavailable unless row && st && owned_actor?(e,row) && !$player.party.empty?
      job=row.last
      wins=st.fetch("wins")
      return :already_won if wins.include?(job.to_s)
      return :not_yet unless VICTORIES[wins.length]==job.to_s
      identity=$PokemonGlobal.instance_variable_get(FIELD)
      type=job==:grunt ? GRUNT : CAPTAIN
      return :missing_catalog unless (job==:grunt || install_captain_type!) &&
        GameData::TrainerType.exists?(type) && (team=authored_team(job,st.fetch("starter")))
      if job==:ilima && !st["healed"]
        say("Ilima: Vou cuidar da sua equipe antes da nossa batalha.")
        $player.heal_party
        st=st.merge("healed"=>true).freeze
        identity=st
        $PokemonGlobal.instance_variable_set(FIELD,st)
      end
      return :declined unless ask(row.first)
      return :unavailable unless owned_actor?(e,row) && $PokemonGlobal.instance_variable_get(FIELD).equal?(identity)
      foe=NPCTrainer.new(job==:grunt ? "Recruta" : "Ilima",type,e.id)
      foe.party=team
      foe.lose_text="Boa batalha!"
      @role=job
      here=true
      observed=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |d,can_lose| observed=d if can_lose })
      outcome=TrainerBattle.start_core(foe)
      A.need(outcome==observed && owned_actor?(e,row) && !$game_temp.player_transferring,
        "Hauoli battle returned outside the original event")
      return :retry if outcome==2
      A.need(outcome==1 && $PokemonGlobal.instance_variable_get(FIELD).equal?(identity),"non-native Hauoli victory")
      $PokemonGlobal.instance_variable_set(FIELD,st.merge("wins"=>(wins+[job.to_s.freeze]).freeze).freeze)
      say(job==:grunt ? "Hau: Os dois recrutas foram embora!" : "Ilima: Você está pronto para o desafio de Verdant Cavern.")
      :won
    ensure
      if here
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
        @role=nil
      end
    end
  end
end
