# Run after the genuine Violet New Game prefix, still in the same engine and same save.
module PaldeaKitakamiMossuiNative
  P=PaldeaApprovedIntroNative
  V=PaldeaKitakamiVisit
  M=PaldeaMossuiOpening
  G=PaldeaExpansionGate
  S=PaldeaMossuiStudy
  MARKER="PALDEA_APPROVED_NATIVE_KITAKAMI_MOSSUI_OK".freeze
  INVITATION="Briar: A Academia vai fazer um estudo de campo em Kitakami. Quer viajar comigo agora?".freeze
  D=P::DELTA
  NATIVE_LINES=[
    "Briar: Um dos alunos passou mal na viagem. Vou ficar aqui com ele.",
    "Briar: Siga a estrada ao norte até Mossui e avise o responsável pelo Centro Comunitário.",
    "Carmine: Então vocês são da Academia de Paldea? Quero ver como você batalha.",
    "Kieran: O Centro Comunitário fica logo ali. Podemos avisar o responsável pela viagem.",
    S::WELCOME,
    "Responsável: Fique no Centro esta noite. Amanhã começa o trabalho de campo.",
    "De manhã, sua equipe está recuperada. Fale com o responsável para começar a excursão.",
    "Você recebeu o Roto-Stick!",
    "Responsável: A atividade é registrar as três placas da história de Kitakami em fotos.",
  ].freeze
  EXPECTED_DIALOGUES={
    "kit_mossui_briefing"=>NATIVE_LINES[0,2],
    "kit_carmine_result"=>NATIVE_LINES[2,2],
    "kit_caretaker"=>NATIVE_LINES[4,2],
    "kit_study_rest"=>NATIVE_LINES[6,1],
    "kit_study_briefed"=>NATIVE_LINES[7,2],
  }.freeze

  def self.choice; @choice; end
  def self.choice=(choice); @choice=choice; end
  def self.armed?; @armed==true; end
  def self.trace; @trace; end
  def self.expect(line)
    P.need(@expected_dialogues.shift==line,"Unexpected genuine Kitakami dialogue #{line.inspect}")
  end

  module Dialogues
    private
    def pbMessage(line,*args,&block)
      n=PaldeaKitakamiMossuiNative
      if [n::S::REST,n::S::BACK,n::S::REVISIT].include?(line)
        n::P.need(args==[[_INTL("Yes"),_INTL("No")],2] && !block && [0,1].include?(n.choice),
                  "Unexpected Mossui Study confirmation")
        picked=n.choice
        n.choice=nil
        return picked
      end
      if line==n::INVITATION
        n::P.need(args==[["Viajar","Agora não"],1] && !block && [0,1].include?(n.choice),
                  "Unexpected Briar invitation prompt")
        picked=n.choice
        n.choice=nil
        return picked
      end
      if n::NATIVE_LINES.include?(line)
        n::P.need(args.empty? && !block,"Unexpected Kitakami dialogue parameters")
        n.expect(line)
        return 0
      end
      super
    end
  end

  module BattleLocal
    def create_battle_scene
      scene=super
      if PaldeaKitakamiMossuiNative.armed?
        PaldeaKitakamiMossuiNative::P.need(scene.is_a?(Battle::Scene),"Missing native Carmine battle scene")
        scene.extend(CarmineMenus)
      end
      scene
    end
  end

  module CarmineMenus
    N=PaldeaKitakamiMossuiNative
    def pbStartBattle(battle)
      super
      opponents=battle.pbParty(1).compact
      witness=opponents.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }
      N::P.need(Array(battle.opponent).size==1 &&
                Array(battle.opponent)[0].trainer_type==PaldeaMossuiRuntime::TYPE &&
                witness==N::M::ROSTERS[:before] && battle.canLose && opponents.none?(&:terastal_able?),
                "Wrong first Carmine battle: #{witness.inspect}")
      N.trace[:starts]+=1
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end
    def pbFightMenu(index,*)
      hero=@battle.battlers.fetch(index)
      foe=@battle.battlers.compact.find { |b| b.opposes?(index) && !b.fainted? }
      N::P.need(hero && foe && N.trace[:moves]<16,"Controlled Carmine battle stalled")
      move={POOCHYENA: :CLOSECOMBAT,VULPIX: :EARTHQUAKE,POLTCHAGEIST: :NIGHTSLASH}.fetch(foe.species)
      slot=hero.moves.index { |m| m && m.id==move && m.pp>0 }
      N::P.need(!slot.nil? && (yield slot),"Native move selection rejected")
      N.trace[:moves]+=1
    end
    def pbEndBattle(result)
      N.trace[:ends]<<[result,@battle.decision,@battle.pbParty(1).compact.map(&:hp)]
      super
    end
  end

  def self.start_fixture
    @party=$player.party.dup
    qa=Pokemon.new(:SCYTHER,45)
    qa.moves.clear
    [:CLOSECOMBAT,:EARTHQUAKE,:NIGHTSLASH].each { |m| qa.learn_move(m) }
    @cash=$player.money
    $player.party.replace([qa])
    @armed=true
  end

  def self.restore_fixture
    return unless @party
    $player.party.replace(@party)
    @party=nil
    @armed=false
  end

  def self.validate(stage)
    save=$PokemonGlobal
    P.need(!G.kitakami_ending?(save) && !G.blueberry_story?(save),"Mossui first visit invented a DLC ending")
    wanted=case stage
           when "kit_trip_declined" then nil
           when "kit_trip_accepted","kit_road_locked" then :trip_accepted
           else :sent_to_mossui
           end
    P.need(V.phase(save)==wanted,"Wrong trip phase after #{stage}")
    if stage.start_with?("kit_study_") ||
       %w[kit_carmine_result kit_center_entered kit_center_return kit_center_reentered kit_caretaker].include?(stage)
      P.need(M.outcome(save)==:won && M.center_access?(save) && $player.money==@cash+728,
             "Carmine win did not unlock the room or keep the exact one-time prize")
    else
      P.need(M.outcome(save).nil? && !M.center_access?(save),"Community Center unlocked before Carmine")
    end
    study=case stage
          when "kit_caretaker" then :checked_in
          when "kit_study_rest" then :rested
          else stage.start_with?("kit_study_") ? :briefed : nil
          end
    P.need(S.phase(save)==study && $bag.quantity(S::ITEM)==(study==:briefed ? 1 : 0),
           "Mossui study milestone or exact Roto-Stick count missing")
    if [:rested,:briefed].include?(study)
      P.need($player.party.first.hp==$player.party.first.totalhp,"Mossui recovery did not heal the real starter")
    end
  end

  def self.run
    P.need(P.pos==[8002,98,46],"Violet prefix did not finish at the expected Mesagoza exit")
    path=File.realpath(ENV.fetch("PALDEA_NATIVE_PROFILE"))
    nonce=ENV.fetch("PALDEA_NATIVE_NONCE")
    full=File.binread(File.join(path,"kitakami.tsv"))
    opening=File.binread(File.join(path,"intro.tsv"))
    P.need(full.start_with?(opening),"Itinerary does not extend the same verified New Game")
    @trace={starts:0,moves:0,ends:[]}
    Object.prepend(Dialogues)
    BattleCreationHelperMethods.singleton_class.prepend(BattleLocal)
    actions=walks=loads=0
    latest=nil
    full.delete_prefix(opening).lines.each do |line|
      op,*cols=line.chomp.split("\t")
      File.binwrite(File.join(path,"stage.txt"),"Kitakami #{op} #{P.pos.inspect} #{cols.inspect}")
      case op
      when "walk"
        d,*expected=cols.map { |s| Integer(s,10) }
        P.motion(d)
        P.need(P.pos==expected,"Native waypoint missing in Kitakami")
        walks+=1
      when "action"
        dir,mid,x,y,owner,id,tx,ty=cols.first(8).map { |s| Integer(s,10) }
        label,step=cols.last(2)
        dx,dy=D.fetch(dir)
        current=$game_map.events[id]
        P.need($game_map.map_id==owner && current && current.trigger==0 && [current.x,current.y]==[tx,ty] &&
               current.name==label && [$game_player.x+dx,$game_player.y+dy]==[tx,ty],
               "Kitakami scenario hit wrong actual event: #{label}")
        @choice=1 if step=="kit_trip_declined"
        @choice=0 if %w[kit_trip_accepted kit_study_rest kit_study_home kit_study_revisit].include?(step)
        @choice=1 if step=="kit_study_home_declined"
        $player.party.first.hp=1 if step=="kit_study_rest"
        @expected_dialogues=EXPECTED_DIALOGUES.fetch(step,[]).dup
        start_fixture if step=="kit_carmine_result"
        begin
          $game_player.turn_generic(dir)
          P.need($game_player.check_event_trigger_there([0]),"No actual authored event queued")
          if armed?
            limit=System.uptime+150
            idle=0
            until idle>=2
              P.frame
              queued=$game_map.events.values.any? { |ev| ev.starting }
              busy=$game_player.moving? || $game_player.jumping? || $game_temp.player_transferring ||
                pbMapInterpreter.running? || queued
              idle=busy ? 0 : idle+1
              P.need(System.uptime<limit,"Native Carmine battle timed out")
            end
          else
            P.wait_engine
          end
        ensure
          restore_fixture if step=="kit_carmine_result"
        end
        P.need(@expected_dialogues.empty?,"Native Kitakami scene did not present its required lines")
        P.need(@choice.nil? && P.pos==[mid,x,y],"Native action reached wrong coordinates for #{label}")
        if step.start_with?("kit_")
          latest=step
          validate(step)
        end
        actions+=1
      when "save"
        P.reopen(File.join(path,"saves"),cols.map { |s| Integer(s,10) })
        validate(latest)
        loads+=1
      else
        raise "Unexpected QA operation #{op}"
      end
    end
    P.need(actions==22 && loads==7 && walks>80 && @trace[:starts]==1 && @trace[:moves]>=3 &&
           @trace[:ends]==[[1,1,[0,0,0]]] && latest=="kit_study_revisit",
           "Missing native battle, full walk, or save/reload evidence")
    File.binwrite("Data/paldea-native-kitakami-witness.tsv",[nonce,MARKER,walks,actions,loads,@trace[:moves]].join("\t")+"\n")
    puts MARKER
  end
end
