# frozen_string_literal: true
# Candidate adapter: slot/route wiring, rewards and native witness are separate.
require_relative "alola_school_progress"
require_relative "alola_primary_v01_outskirts_center"

module BlueAlolaV01School
  C=BlueAlolaV01OutskirtsCenter
  A=BlueAlolaFirstHauPrimary
  L=BlueAlolaPrimaryV01Lab
  START=AlolaStarterEvent
  P=AlolaSchoolProgress
  YARD=6030
  BUILDING=6095
  INTRO=:@blue_alola_v01_school_welcome
  WINS=:@blue_alola_v01_school_wins
  ANNOUNCEMENT=:@blue_alola_v01_school_announcement
  HANDLER=:blue_alola_v01_school_owned_battle
  CALL="BlueAlolaV01School.battle"
  INTRO_CALL="BlueAlolaV01School.welcome"
  K="AlolaV01KukuiKanto"
  F="AlolaV01LillieKanto"
  # name, map, event, actor position, approach, face, sprite, trainer type, gender
  TRAINERS={
    hiromi: ["Hiromi",YARD,5,[30,17],[29,17],6,F,:LASS,1],
    joey: ["Joey",YARD,6,[3,22],[3,23],8,K,:YOUNGSTER,0],
    joseph: ["Joseph",YARD,7,[15,21],[15,22],8,K,:YOUNGSTER,0],
    mia: ["Mia",BUILDING,5,[18,6],[18,7],8,F,:LASS,1],
    emily: ["Emily",BUILDING,6,[13,23],[13,24],8,F,:LASS,0]
  }.transform_values { |v| v.map(&:freeze).freeze }.freeze
  TOKENS=TRAINERS.to_h { |role,_| [role,Object.new.freeze] }.freeze
  HOST=["Kukui e Emily",YARD,4,[27,24],[26,24],6,K].freeze

  class << self
    attr_reader :outcome, :gift_outcome

    def context
      return nil unless C.visited? && $player && $PokemonGlobal
      journey=$PokemonGlobal.instance_variable_get(START::JOURNEY)
      receipt=START.receipt
      return nil unless journey.is_a?(Hash) && journey["trainer"]==$player.id &&
        journey["owner"].is_a?(String) && journey["edition"].is_a?(String) && receipt.is_a?(Hash)
      [journey.fetch("owner"),journey.fetch("edition"),receipt]
    end

    def progress(state=nil)
      r=context
      return nil unless r
      p=P.new(owner:r[0],edition:r[1],starter_receipt:r[2],actors:TOKENS,prior:state)
      p.checkpoint ? p : nil
    end

    def seal(key)
      p=progress
      return nil unless p
      p.checkpoint.slice("owner","edition","starter").merge("key"=>key).freeze
    end

    def welcomed?
      r=seal("alola:usum:school:welcome")
      r && $PokemonGlobal.instance_variable_get(INTRO)==r
    end

    def announced?
      return false unless welcomed?
      p=progress($PokemonGlobal.instance_variable_get(WINS))
      r=seal("alola:usum:school:announcement")
      p && (P::STUDENTS.keys.map(&:to_s)-p.checkpoint.fetch("wins")).empty? &&
        $PokemonGlobal.instance_variable_get(ANNOUNCEMENT)==r
    end

    def at_owned_event?(row,script)
      name,id,local,actor,stand,face,sprite=row
      mp=$game_map
      i=pbMapInterpreter
      return nil unless A.position==[id,*stand] && $game_player.direction==face &&
        ((id==YARD && [mp.width,mp.height]==[36,29]) ||
         (id==BUILDING && [mp.width,mp.height]==[34,30])) &&
        i.running? && (e=i.get_self) && e.id==local && e.equal?(mp.events[local])
      L.actor?(local,"Alola V01: "+name,*actor,sprite) &&
        L.exact_commands?(e.list,[355,0],[[script],[]]) ? e : nil
    end

    def say(line); pbMessage(line); end
    def ask(name); pbConfirmMessage("#{name}: Vamos batalhar?"); end

    def welcome
      return @outcome=:unavailable unless at_owned_event?(HOST,INTRO_CALL)
      r=seal("alola:usum:school:welcome")
      return @outcome=:unavailable unless r
      old=$PokemonGlobal.instance_variable_get(INTRO)
      if old
        @gift_outcome=BlueAlolaV01SchoolGifts.grant(:intro) if old==r
        return @outcome=(old==r ? :already_welcomed : :unavailable)
      end
      say("Emily: Quero que você enfrente quatro alunos da escola. Procure no pátio e no térreo.")
      $PokemonGlobal.instance_variable_set(INTRO,r)
      @gift_outcome=BlueAlolaV01SchoolGifts.grant(:intro)
      @outcome=:welcomed
    end

    def announce_after_joseph
      return false unless welcomed? && at_owned_event?(TRAINERS.fetch(:joseph),CALL) &&
        BlueAlolaV01SchoolGifts.received?(:joseph)
      return true if announced?
      p=progress($PokemonGlobal.instance_variable_get(WINS))
      return false unless p && p.checkpoint.fetch("wins").sort==P::STUDENTS.keys.map(&:to_s).sort
      say("Alto-falante: A professora Emily espera você no andar de cima.")
      $PokemonGlobal.instance_variable_set(ANNOUNCEMENT,seal("alola:usum:school:announcement"))
      true
    end

    def battle
      role=TRAINERS.find { |_,r| at_owned_event?(r,CALL) }&.first
      @gift_outcome=nil
      @outcome=play_battle
      if [:won,:already_won].include?(@outcome) && [:mia,:joseph,:emily].include?(role)
        @gift_outcome=BlueAlolaV01SchoolGifts.grant(role)
        announce_after_joseph if role==:joseph
      end
      @outcome
    end

    def play_battle
      started_here=false
      return :unavailable if @active || !welcomed? || $player.party.empty? ||
        BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
      picked=TRAINERS.find { |_,r| at_owned_event?(r,CALL) }
      return :unavailable unless picked
      role,row=picked
      old=$PokemonGlobal.instance_variable_get(WINS)
      p=progress(old)
      return :unavailable unless p
      return :already_won if p.checkpoint.fetch("wins").include?(role.to_s)
      return :locked unless (specification=p.expected(role)) && (role!=:emily || announced?)
      name,id,local,_,stand,_,_,type,gender=row
      if role==:emily
        species,level=specification
        form=0
        item=nil
      else
        species,form,level,item=specification
      end
      mon_data=GameData::Species.get_species_form(species,form)
      return :missing_catalog unless mon_data && mon_data.form==form &&
        GameData::TrainerType.exists?(type) && (item.nil? || GameData::Item.exists?(item))
      return :declined unless ask(name)
      return :unavailable unless at_owned_event?(row,CALL) && $PokemonGlobal.instance_variable_get(WINS).equal?(old)
      foe=NPCTrainer.new(name,type,local)
      mon=Pokemon.new(mon_data.id,level)
      mon.gender=gender
      mon.item=item if item
      foe.party=[mon]
      foe.lose_text="Boa batalha!"
      token=Object.new
      return :unavailable unless p.start(student:role,actor:TOKENS.fetch(role),battle:token,foe:foe,
        roster:specification)
      @active=started_here=true
      decision=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HANDLER,proc { |d,can_lose| decision=d if can_lose })
      outcome=TrainerBattle.start_core(foe)
      A.need(A.position==[id,*stand] && !$game_temp.player_transferring && outcome==decision,
        "School trainer ended outside its native event")
      result=p.finish(battle:token,foe:foe,callback:decision,returned:outcome,defeated:outcome==1)
      return result unless result==:recorded
      $PokemonGlobal.instance_variable_set(WINS,p.checkpoint)
      :won
    ensure
      if started_here
        EventHandlers.remove(:on_end_battle,HANDLER)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
  end
end
