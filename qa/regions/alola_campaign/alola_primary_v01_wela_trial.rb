# frozen_string_literal: true
require_relative "alola_primary_v01_wela_summit"

module BlueAlolaV01WelaTrial
  S=BlueAlolaV01WelaSummit
  A=BlueAlolaFirstHauPrimary
  INV=BlueAlolaV01VerdantReward::INV
  FIELD=:@blue_alola_v01_kiawe_dances
  REWARD=:@blue_alola_v01_kiawe_gifts
  HOOK=:blue_alola_v01_wela_trial_outcome
  HIKER=:ALOLAN_USUM_HIKER
  FIRE=:FIRIUMZ
  BALL=:QUICKBALL
  RIDE=:CHARIZARD_GLIDE
  DANCERS={10=>[49,7],11=>[51,7],12=>[53,7]}.freeze
  GUESTS={15=>[51,6,"NPC_USUM_Hiker"],16=>[51,8,"object_MAROWAK_1"]}.freeze
  QUIZZES=[
    ["Qual dos três Marowak mudou de pose?",["O da esquerda","O do meio","O da direita","Ver de novo","Sair"],1],
    ["O que mudou com a chegada do caminhante?",["O lado dos Marowak","O jeito de sorrir","A cor do chão","Ver de novo","Sair"],1],
    ["Quem surpreendeu o grupo na última apresentação?",["O guia","O caminhante","O Marowak Totem","Ver de novo","Sair"],2]
  ].freeze
  ROSTER=[
    [:MAROWAK,1,18,0,:CURSEDBODY,[:FLAMEWHEEL,:BONECLUB,:TAILWHIP,:GROWL],nil],
    [:MAGMAR,0,19,0,:FLAMEBODY,[:SMOKESCREEN,:FEINTATTACK,:FIRESPIN,:CLEARSMOG],nil],
    [:MAROWAK,1,22,0,:CURSEDBODY,[:HEX,:FLAMEWHEEL,:BRICKBREAK,:DETECT],:THICKCLUB],
  ].freeze
  ALLY={species: :SALAZZLE,form:0,level:20,gender:1,ability: :CORROSION,
        moves:[:POISONGAS,:VENOSHOCK,:FLAMEBURST,:TORMENT]}.freeze

  class << self
    attr_reader :outcome,:round
    def active?; !!@armed; end
    def say(line); S.say(line); end
    def ready_prompt; pbConfirmMessage("Kiawe: Quer observar as duas danças?"); end
    def choose(n)
      label,options,_=QUIZZES.fetch(n)
      pbMessage(label,options,-1)
    end

    def state
      return nil unless S::P.invited?
      row=$PokemonGlobal.instance_variable_get(FIELD)
      row=0 if row.nil?
      row if (0..3).include?(row)
    end
    def completed?
      state==3 && $PokemonGlobal.instance_variable_get(REWARD)==[FIRE,BALL,10,RIDE]
    end

    def performers
      each= DANCERS.map { |id,xy|
        e=$game_map.events[id]
        e if e && [e.x,e.y]==xy && e.character_name=="object_MAROWAK_1" &&
          e.name=="Alola V01: Marowak dançarino #{id-9}" && e.list.map(&:code)==[0]
      }
      extra=GUESTS.map { |id,(x,y,sprite)|
        e=$game_map.events[id]
        e if e && [e.x,e.y,e.character_name]==[x,y,sprite] && e.list.map(&:code)==[0]
      }
      all=each+extra
      all if all.none?(&:nil?)
    end

    def pose(group,dirs,seconds)
      group.take(3).zip(dirs).each { |e,d| e.direction=d }
      pbWait(seconds)
    end

    def dance(n)
      troupe=performers
      return false unless troupe
      saved=troupe.map { |e| [e.direction,e.opacity] }
      begin
        say("Kiawe: Observe a primeira apresentação.")
        pose(troupe,[4,2,6],0.30)
        pose(troupe,[8,8,8],0.30)
        pose(troupe,[2,2,2],0.65)
        say("Kiawe: Observe a segunda apresentação.")
        pose(troupe,[4,2,6],0.30)
        pose(troupe,[8,8,8],0.30)
        if n==0
          pose(troupe,[2,6,2],1.0)
        elsif n==1
          guest=troupe[3]
          guest.opacity=255
          guest.direction=2
          pose(troupe,[2,2,2],0.6)
          say("O caminhante apareceu atrás dos dançarinos com um sorriso.")
        else
          guest=troupe[4]
          guest.opacity=255
          guest.direction=2
          pose(troupe,[4,2,6],1.0)
          say("Um quarto Marowak entrou no centro. Os outros abriram espaço.")
        end
        true
      ensure
        troupe.zip(saved).each { |event,(dir,opacity)| event.direction=dir; event.opacity=opacity }
      end
    end

    def opponent(n)
      sp,form,level,gender,ab,moves,item=ROSTER.fetch(n)
      return nil unless GameData::Species.exists?(sp) &&
        GameData::Species.get_species_form(sp,form).form==form && GameData::Ability.exists?(ab) &&
        moves.all? { |i| GameData::Move.exists?(i) } && (!item || GameData::Item.exists?(item))
      pk=Pokemon.new(sp,level)
      pk.form=form
      pk.gender=gender
      pk.ability=ab
      pk.moves=moves.map { |i| Pokemon::Move.new(i) }
      pk.item=item
      pk
    end

    def trial
      @outcome=:blocked
      n=state
      return @outcome unless n && S.owns?(:kiawe) && !active? && !$PokemonGlobal.surfing
      return @outcome=award if n==3
      return @outcome=:declined unless ready_prompt
      loop do
        return @outcome=:invalid_scene unless S.owns?(:kiawe) && state==n && dance(n)
        answer=choose(n)
        next if answer==3
        return @outcome=:declined if answer.nil? || answer<0 || answer==4
        unless answer==QUIZZES[n][2]
          say("Kiawe: Ainda não. Você pode ver as duas danças de novo.")
          return @outcome=:try_dance_again
        end
        break
      end
      @outcome=fight(n)
    end

    def install!
      sc=BattleCreationHelperMethods.singleton_class
      sc.prepend(SceneHook) unless sc.ancestors.include?(SceneHook)
      return if @midbattle
      MidbattleHandlers.add(:midbattle_scripts,:blue_alola_v01_wela_salazzle,proc { |b,_i,_j,trigger|
        if trigger=="RoundStartCommand_1_foe"
          BlueAlolaV01WelaTrial.call_first_ally(b)
        end
      })
      @midbattle=true
    end

    def fight(n)
      cleanup=false
      return :unavailable unless S.owns?(:kiawe) && state==n && !active? && !$DEBUG &&
        !$game_temp.player_transferring && $player.able_party.any? && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      pk=opponent(n)
      return :missing_catalog unless pk && (n!=1 || GameData::TrainerType.exists?(HIKER)) &&
        (n!=2 || (GameData::Species.exists?(ALLY[:species]) && GameData::Ability.exists?(ALLY[:ability]) &&
                  ALLY[:moves].all? { |i| GameData::Move.exists?(i) }))
      @armed=cleanup=true
      @seed=pk
      @round=n
      @called=false
      @ally=0
      install!
      origin=$PokemonGlobal
      EventHandlers.add(:on_end_battle,HOOK,proc { |v,can_lose| @after=[v,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      if n==2
        setBattleRule("sosbattle","totembattle",[:SPEED,2],"setsospokemon",ALLY,
                      "midbattleScript",:blue_alola_v01_wela_salazzle)
      elsif n==0
        setBattleRule("nososbattle")
      end
      result=if n==1
        npc=NPCTrainer.new("David",HIKER,0)
        npc.party=[pk]
        npc.lose_text="Sua atenção à dança foi melhor que a minha!"
        TrainerBattle.start_core(npc)
      else
        WildBattle.start_core(pk)
      end
      A.need(@battle && @after==[result,true] && @decision==result && origin.equal?($PokemonGlobal) &&
        S.owns?(:kiawe) && state==n && !$game_temp.player_transferring,"wrong Wela trial battle result")
      return :retry if result==2
      A.need(result==1 && @battle.pbParty(1).compact.all?(&:fainted?) && (n!=2 || @ally==1),
        "Wela did not witness the full native trial victory")
      origin.instance_variable_set(FIELD,n+1)
      say(n==2 ? "Kiawe: Você venceu o Totem. Fale comigo para receber a recompensa." :
                  "Kiawe: Acertou a dança e venceu a batalha. A próxima está pronta.")
      :won
    ensure
      if cleanup
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @armed=@seed=@round=@battle=@decision=@after=@called=@ally=nil
      end
    end

    def started(b)
      @battle=b if @battle.nil? && @round==1
      @battle=b if @battle.nil? && @round!=1 && !BlueCampaign.active?
      foe=b.pbParty(1).compact
      p=foe.first
      A.need(active? && @battle.equal?(b) && p && foe.one? &&
        b.wildBattle? == (@round!=1) && [p.species,p.form,p.ability_id,p.moves.map(&:id),p.item_id]==
          ROSTER.fetch(@round).values_at(0,1,4,5,6) && (@round==1 || p.level==ROSTER[@round][2]),
        "Wela battle roster or phase differs")
      b.disablePokeBalls=true
    end

    def keep_fixed?(b,args)
      return false unless active? && @round!=1 && S.owns?(:kiawe) &&
        (args[4].nil? || Array(args[4]).empty?) && args[2].is_a?(Array) &&
        args[2].one? && args[2].first.equal?(@seed)
      A.need(!@battle,"Wela initialized the scripted fight twice")
      @battle=b
      true
    end

    def call_first_ally(b)
      return unless active? && @round==2 && @battle.equal?(b) && !@called
      foe=b.battlers[1]
      return unless foe && foe.canSOSCallSimple?
      @called=true
      b.pbSetSOSChain(foe)
      b.pbCallForHelpSimple(foe)
    end

    def join(b,index)
      e=b.battlers[index]
      A.need(@battle.equal?(b) && @round==2 && @ally==0 && e &&
        [e.species,e.level,e.ability_id,e.moves.map(&:id)]==[ALLY[:species],ALLY[:level],ALLY[:ability],ALLY[:moves]],
        "Wela native SOS ally was not Salazzle")
      @ally+=1
      b.sosBattle=false
    end

    def ended(b,out)
      A.need(@battle.equal?(b) && @decision.nil? && b.decision==out,"unowned Wela battle result")
      @decision=out
    end

    def award
      return :already_awarded if completed?
      return :missing_catalog unless GameData::Item.exists?(FIRE) && GameData::Item.exists?(BALL) &&
        GameData::Item.get(FIRE).has_flag?("ZCrystal")
      old=INV.inventory
      parcel={BALL=>10}
      parcel[FIRE]=1 if old.fetch(FIRE,0)==0
      return :bag_full unless parcel.all? { |i,n| $bag.can_add?(i,n) }
      expected=old.merge(parcel) { |_id,n,add| n+add }
      unless parcel.all? { |i,n| $bag.add(i,n) } && INV.inventory==expected
        after=INV.inventory
        parcel.each_key do |i|
          delta=after.fetch(i,0)-old.fetch(i,0)
          $bag.remove(i,delta) if delta>0
        end
        A.need(INV.inventory==old,"Firium Z and Quick Balls did not roll back")
        return :bag_full
      end
      $PokemonGlobal.instance_variable_set(REWARD,[FIRE,BALL,10,RIDE].freeze)
      say("Kiawe: Firium Z permite usar Inferno Overdrive. Aqui estão também dez Quick Balls.")
      say("Kiawe: Registrei Charizard Glide no Ride Pager.")
      :awarded
    end
  end

  module Witness
    def pbStartBattle(b)
      BlueAlolaV01WelaTrial.started(b)
      super
    end
    def pbSOSJoin(index)
      BlueAlolaV01WelaTrial.join(@battle,index)
      super
    end
    def pbEndBattle(v)
      BlueAlolaV01WelaTrial.ended(@battle,v)
      super
    end
  end
  module SceneHook
    def create_battle_scene
      s=super
      s.extend(Witness) if BlueAlolaV01WelaTrial.active?
      s
    end
  end
end
