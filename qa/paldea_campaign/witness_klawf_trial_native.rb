# Windows test only. Native movement, map events, transfers and save/load are not stubbed.
module PaldeaApprovedIntroNative
  MARKER="PALDEA_APPROVED_NATIVE_KLAWF_DEN_OK".freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  FACTS={"none"=>[false,false,false],"mom"=>[true,false,false],
         "gear"=>[true,true,false],"intro"=>[true,true,true],
         "declined"=>[true,true,true],"partner"=>[true,true,true],"beach"=>[true,true,true],"gift"=>[true,true,true],"tutorial"=>[true,true,true],"caught"=>[true,true,true],"cove"=>[true,true,true],"fed"=>[true,true,true],"g1"=>[true,true,true],"g2"=>[true,true,true],
         "g3"=>[true,true,true],"rescued"=>[true,true,true],"swift"=>[true,true,true],"arven"=>[true,true,true],"viewed"=>[true,true,true],"clinic"=>[true,true,true],"healed"=>[true,true,true],"rival"=>[true,true,true],"star1"=>[true,true,true],"star2"=>[true,true,true],
         "star3"=>[true,true,true],"welcome"=>[true,true,true]}.freeze
  CHOICES={"Quer escolher Quaxly?"=>1,"Quer escolher Fuecoco?"=>0}.freeze

  ACADEMY_PHASES=%w[homeroom staff cafeteria director dorm].freeze
  DESK_CHOICES={
    "desk_cancel"=>["Sala 1-A","Voltar"],
    "desk_homeroom"=>["Sala 1-A","Voltar"],
    "desk_staff"=>["Sala 1-A","Sala dos professores","Cantina","Voltar"],
    "desk_cafeteria"=>["Sala 1-A","Sala dos professores","Cantina","Voltar"],
    "desk_director"=>["Sala 1-A","Sala dos professores","Cantina","Gabinete do diretor","Voltar"],
    "desk_dorm"=>["Sala 1-A","Sala dos professores","Cantina","Gabinete do diretor","Dormitório","Voltar"],
    "desk_schoolyard"=>["Sala 1-A","Sala dos professores","Cantina","Gabinete do diretor","Dormitório","Pátio da Academia","Voltar"],
  }.freeze
  DESK_ANSWER={"desk_cancel"=>1,"desk_homeroom"=>0,"desk_staff"=>1,"desk_cafeteria"=>2,
               "desk_director"=>3,"desk_dorm"=>4,"desk_schoolyard"=>5}.freeze
  DESK_PROMPT="Selecione um destino da Academia.".freeze
  DORM_PROMPT="Descansar na cama do dormitório?".freeze
  TREASURE_TALK=[
    "Jacq: Boas-vindas à turma 1-A! Sou o professor de Biologia. Pode se sentar na segunda fileira.",
    "Nemona: Aquela era Geeta, La Primera! Quero que você desafie os oito ginásios e tente alcançar o nível de Campeão.",
    "Arven: Preciso de ajuda com os cinco Titãs. As Herba Mystica que eles guardam têm propriedades especiais.",
    "Arven: Leve esta Poeira Estelar. Obrigado por me ouvir.",
    "Seu Rotom Phone toca. Cassiopeia pede sua ajuda com a Operação Starfall.",
    "Clavell: Alguém da Área Zero quer falar com você.",
    "Sada: Conheço Koraidon. Ele precisa recuperar as forças. Posso confiar os cuidados dele a você?",
    "Alguns dias se passam. Um anúncio pede que os alunos se reúnam no pátio.",
    "Clavell: Começa hoje o projeto de campo da Academia Naranja: a Caça ao Tesouro!",
    "Clavell: Viajem por Paldea e descubram o que é valioso para vocês. Não entrem na Grande Cratera.",
    "Nemona: Na Rota da Vitória, desafie os oito ginásios e depois tente alcançar o nível de Campeão.",
    "Arven: No Caminho das Lendas, procure comigo os cinco Titãs e as Herba Mystica.",
    "Cassiopeia liga: Na Operação Starfall, ajude a desmantelar as cinco bases da Equipe Star.",
    "Arven: E quando encontrarmos as ervas, vou fazer um sanduíche que até Koraidon vai querer provar.",
  ].freeze

  BLOCKED_PROVINCE="Conclua a apresentação da Caça ao Tesouro na Academia antes de seguir.".freeze

  KLAWF_PROMPT="Arven preparou um sanduíche com a Herba Mystica Doce. Quer compartilhar com Koraidon?".freeze
  KLAWF_LINES=[
    "O Klawf Titã desce da encosta e bloqueia o caminho!",
    "Klawf escapou em direção à entrada rochosa.",
    "Arven: Ele ficou mais forte! Meu Shellder vai lutar ao seu lado.",
    "Arven: Vencemos! Vamos ver o que o Klawf encontrou na caverna.",
    KLAWF_PROMPT,KLAWF_PROMPT,
    "Arven: Você achou a primeira Herba Mystica. É só o começo da nossa busca!",
    "Koraidon comeu o sanduíche e recuperou parte da força."
  ].freeze

  def self.klawf_phase; @klawf_phase; end
  def self.klawf_trace; @klawf_trace||={seen:[],moves:0,ended:[],targets:[]}; end

  def self.confirm_klawf_target?
    @confirm_klawf_target==true
  end

  def self.with_klawf_target
    need(klawf_phase==:chase && !confirm_klawf_target?,"Unowned or repeated Titan target prompt")
    @confirm_klawf_target=true
    yield
  ensure
    @confirm_klawf_target=false
  end

  module AutoClose
    private
    def pbMessage(line,*args,&block)
      answer=PaldeaApprovedIntroNative.dialogue_answer(line,args,block)
      return answer unless answer.nil?
      super
    end
  end

  def self.dialogue_answer(line,args,block)
    if line==KLAWF_PROMPT
      need([0,1].include?(@herba_choice) && args==[["Compartilhar","Agora não"],2] && !block,
           "Sweet Herba prompt did not match the planned choice")
      @messages<<line
      return @herba_choice
    end
    return nil unless @messages
    if CHOICES.key?(line)
      need(args==[["Sim","Não"],2] && !block && @choice_prompt==line,
           "Unexpected native starter choice: #{line.inspect}")
      @choice_prompt=nil
      @messages<<line
      return CHOICES.fetch(line)
    end
    if line==NURSE_ASK
      need(args==[[_INTL("Yes"),_INTL("No")],2] && @clinic_choice && !block,"Unexpected nursing choice")
      answer=@clinic_choice-1
      @clinic_choice=nil
      @messages<<line
      return answer
    end
    if [VERSION_PROMPT,FOOD_PROMPT,DROP_PROMPT,UP_PROMPT,DOWN_PROMPT,ROUND_PROMPT].include?(line)
      expected_args=line==VERSION_PROMPT ? [PaldeaOpeningCovePath::CHOICES,3] : [["Sim","Não"],2]
      need(args==expected_args && !block && @cove_choice && @cove_choice[0]==line,
           "Unexpected native cove choice #{line.inspect}")
      answer=@cove_choice[1]
      @cove_choice=nil
      @messages<<line
      return answer
    end
    if line==STAR_RETRY
      need([0,2].include?(@star_phase) && args.empty? && !block &&
           @star_trace[:ends].last&.first(3)==[@star_phase,2,2],"Unexpected Team Star retry")
      @messages<<line
      return 0
    end
    if line==DESK_PROMPT
      state=@academy_menu
      need(state && !block && args==[DESK_CHOICES.fetch(state),DESK_CHOICES.fetch(state).length],
           "Academy desk unlocks did not match #{state.inspect}: #{args.inspect}")
      @academy_menu=nil
      @desk_actions<<state
      return DESK_ANSWER.fetch(state)
    end
    if line==DORM_PROMPT
      need(!@dorm_pick.nil? && args==[["Sim","Não"],2] && !block,"Unexpected dorm choice")
      entry=@dorm_pick
      @dorm_pick=nil
      @dorm_choices<<entry
      return entry
    end
    allowed=PaldeaOpeningIntro::LINES.values+["Fale com sua mãe primeiro.",*BEACH_TALK,GATE_BLOCKED,MOM_GIFT,*CATCH_TALK,*COVE_DIALOGUE,*GROTTO_DIALOGUE,*LIGHTHOUSE_DIALOGUE,*CLINIC_LINES,*MESAGOZA_LINES,*ACADEMY_LINES,*TREASURE_TALK,BLOCKED_PROVINCE,*KLAWF_LINES]
    need(args.empty? && !block && allowed.include?(line),"Unexpected dialogue from native interpreter: #{line.inspect}")
    @messages<<line
    0
  end

  BEACH_TALK=["Nemona: Vamos experimentar o que nossos parceiros conseguem fazer?",
              "Nemona: Adicionei a Pokédex ao seu Rotom Phone. Ela vai ajudar na sua jornada.",
              "Nemona: Vamos nos encontrar perto da saída."].freeze

  GATE_BLOCKED="Ainda falta falar com a sua mae depois da praia.".freeze
  MOM_GIFT="Mãe: Leve um sanduíche, cinco Poções e dinheiro para o primeiro dia. Cuide bem do seu parceiro!".freeze

  CATCH_TALK=[
    "Nemona: Aqui estão cinco Poké Bolas! Enfraqueça o Lechonk e escolha uma Poké Bola na Bolsa.",
    "Nemona: Boa captura! Leve mais dez Poké Bolas. A gente se encontra no farol!",
    "Nemona: Você ficou sem Poké Bolas. Use esta para tentar de novo.",
    "Nemona: Vamos tentar de novo? Fale comigo quando estiver pronto."
  ].freeze

  VERSION_PROMPT="Qual versão você quer testar nesta história de Paldea?".freeze
  FOOD_PROMPT="Koraidon parece sem forças. Oferecer o sanduíche da Mãe?".freeze
  COVE_DIALOGUE=[VERSION_PROMPT,
    "Um grito ecoa da enseada. Ao se aproximar, você escorrega pelo barranco.",
    "A passagem ainda está fechada.",FOOD_PROMPT,FOOD_PROMPT,
    "O Pokémon come o sanduíche, recupera as forças e segue em direção à gruta."
  ].freeze

  DROP_PROMPT="Descer para a trilha do farol?".freeze
  GROTTO_DIALOGUE=[
    "Koraidon parte a rocha e olha para trás, esperando por você.",
    "Um grupo de Houndour cerca a passagem. O rugido de Koraidon faz o grupo recuar.",
    "Koraidon parte outra rocha, abrindo caminho para a próxima câmara.",
    "Um Houndoom encurrala você! Antes que seu Pokémon consiga atacar, Koraidon salta para protegê-lo.",
    "Koraidon leva você para fora da gruta. Nemona chama do outro lado da passagem!",
    "Nemona: Que susto! Pegue esta TM032. Ela ensina Swift. Vamos seguir pela trilha até o farol.",
    DROP_PROMPT
  ].freeze

  UP_PROMPT="Subir ao mirante do farol?".freeze
  DOWN_PROMPT="Descer pela escada?".freeze
  LIGHTHOUSE_DIALOGUE=[
    "Arven: Esse é Koraidon. Se quer cuidar dele, mostre o que você consegue fazer numa batalha.",
    "Arven: Se vai cuidar desse Pokémon, fique com a Poké Bola dele.",
    "Encontre Nemona no mirante do farol antes de seguir viagem.",
    UP_PROMPT,
    "Nemona: Olhe para o norte! Lá estão Mesagoza e a Academia.",
    "Nemona: Vamos pela Província Sul e paramos em Los Platos primeiro.",
    DOWN_PROMPT
  ].freeze

  NURSE_ASK="Quer que eu cuide dos seus Pokémon?".freeze
  CLINIC_LINES=[
    "Nemona: Aqui você pode recuperar sua equipe de graça. O balcão azul é a loja e o terminal é a Máquina de MTs.",
    "Nemona: Para começar, tome 5.000 LP e alguns materiais para fabricar MTs.",
    NURSE_ASK,NURSE_ASK,"Sua equipe está recuperada! Volte sempre."
  ].freeze

  ROUND_PROMPT="Contornar o Centro Pokémon para seguir pela trilha?".freeze
  MESAGOZA_LINES=[
    ROUND_PROMPT,
    "Nemona quer falar com você antes de abrir o portão.",
    "Nemona: Você venceu meu Pawmi terastalizado! Leve estes três Revives. Pode seguir pelo portão.",
    "Nemona: Vamos recuperar seu time. Depois pode seguir para Mesagoza."
  ].freeze

  STAR_RETRY="Volte a falar com o recruta quando estiver pronto.".freeze
  ACADEMY_LINES=[
    "A Equipe Star ainda está bloqueando as escadas.",
    "Recruta: Ei, não se meta no recrutamento da Equipe Star!",
    "Nemona: Este é seu Tera Orb. Experimente terastalizar na próxima batalha se quiser!",
    "Recruta: Agora é a minha vez!",
    "Penny: Obrigada pela ajuda!",
    "Nemona: Bem-vindo à Academia Naranja! Aqui no saguão você pode se inscrever para as aulas.",
    "Nemona: Vou contar ao diretor Clavell o que aconteceu com a Equipe Star e com a Penny. A turma 1-A vai começar."
  ].freeze

  def self.star_phase
    @star_phase
  end

  def self.star_trace
    @star_trace
  end

  def self.gate_scope?
    @gate_rival_armed==true
  end

  def self.gate_trace
    @gate_trace
  end

  def self.party_condition
    $player.party.map { |m| [m.species,m.hp,m.status,m.moves.map { |k| [k.id,k.pp] }] }
  end

  def self.arven_scope?
    @arven_armed==true
  end

  def self.arven_trace
    @arven_trace
  end

  def self.capture_scope?
    @capture_armed==true
  end

  def self.capture_trace
    @capture_trace
  end

  def self.dex_back?
    return false unless @native_dex_input
    @native_dex_input=false
    @capture_trace[:dex_back]+=1
    true
  end

  def self.real_dex_brief
    @native_dex_input=true
    yield
  ensure
    @native_dex_input=false
  end

  def self.trace_phase(text)
    File.binwrite(File.join(ENV.fetch("PALDEA_NATIVE_PROFILE"),"stage.txt"),text)
  end

  module DexBackInput
    def trigger?(key)
      return true if key==Input::BACK && PaldeaApprovedIntroNative.dex_back?
      return true if key==Input::USE && PaldeaApprovedIntroNative.confirm_klawf_target?
      super
    end
  end

  module NativeCatchDexBrief
    def pbSceneBrief
      return super unless PaldeaApprovedIntroNative.capture_scope?
      test=PaldeaApprovedIntroNative
      test.need(@species==:LECHONK,"The tutorial attempted to show the wrong Pokédex page: #{@species.inspect}")
      test.trace_phase("Lechonk Pokédex brief: waiting for native Back")
      test.real_dex_brief { super }
      test.trace_phase("Lechonk Pokédex brief: closed")
    end
  end

  def self.rewards
    [$bag.quantity(:POTION),$bag.quantity(PaldeaOpeningFarewell::ITEM),$player.money]
  end

  def self.battle_scope?
    @battle_armed==true
  end

  def self.trace
    @battle_trace
  end

  module RealBattleMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      rival=Array(battle.opponent)
      foes=battle.pbParty(1).compact
      hero=battle.pbParty(0).compact
      test.need(rival.size==1 && rival[0].name=="Nemona" &&
        rival[0].trainer_type==PaldeaOpeningBeachBattle::TYPE &&
        foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==
          [[:SPRIGATITO,5,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE]]] &&
        hero.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==
          [[:FUECOCO,5,:BLAZE,[:TACKLE,:LEER,:EMBER]]] &&
        battle.canLose && battle.decision==0 && battle.captureSuccess.nil?,
        "Native beach battle did not receive the correct rival, starter or rules")
      test.trace[:starts]+=1
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end

    def pbFightMenu(index,*)
      trace=PaldeaApprovedIntroNative.trace
      moves=@battle.battlers.fetch(index).moves
      choice=[:EMBER,:TACKLE,:ROUND].filter_map { |id| moves.index { |m| m && m.id==id && m.pp>0 } }.first
      choice ||= moves.index { |m| m && m.pp>0 && m.damagingMove? }
      PaldeaApprovedIntroNative.need(choice && trace[:moves]<35 && (yield choice),
        "Native Fight menu had no safe damaging choice or timed out")
      trace[:moves]+=1
    end

    def pbEndBattle(result)
      hero=@battle.pbParty(0).compact.map(&:hp)
      foe=@battle.pbParty(1).compact.map(&:hp)
      PaldeaApprovedIntroNative.trace[:finished]<<[result,@battle.decision,hero,foe]
      super
    end
  end

  module CaptureObservations
    def pbCaptureCalc(*args,**kwargs,&block)
      result=super
      target=@battlers.compact.find { |x| x.index.odd? }
      PaldeaApprovedIntroNative.capture_trace[:rolls]<<[
        target && [target.hp,target.totalhp,target.status],
        args.select { |x| x.is_a?(Numeric) || x.is_a?(Symbol) },result
      ]
      result
    end

    def pbThrowPokeBall(*args,**kwargs,&block)
      PaldeaApprovedIntroNative.trace_phase("Lechonk: native Poké Ball throw")
      result=super
      PaldeaApprovedIntroNative.trace_phase("Lechonk: native throw returned decision #{@decision}")
      PaldeaApprovedIntroNative.capture_trace[:throw_engine]<<[
        args.select { |x| x.is_a?(Numeric) || x.is_a?(Symbol) },@decision
      ]
      result
    end
  end

  module RealCatchMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      foes=battle.pbParty(1).compact
      test.need(!battle.trainerBattle? && battle.decision==0 && battle.canLose &&
        battle.captureSuccess==true && !battle.tutorialCapture &&
        foes.map { |m| [m.species,m.level,m.moves.map(&:id)] }==[[:LECHONK,3,[:TACKLE,:TAILWHIP]]],"Native tutorial did not start a real level-three Lechonk battle")
      trace=test.capture_trace
      trace[:starts]+=1
      trace[:thrown_in_battle]=0
      trace[:weakening_turns]=0
      trace[:available_moves]=battle.pbParty(0).compact.first.moves.map(&:id)
      trace[:wild_profile]=foes.map { |m| [m.species_data.catch_rate,m.hp,m.totalhp,m.moves.map(&:id)] }
      battle.extend(CaptureObservations)
    end

    def pbCommandMenu(*)
      # One ordinary Poké Ball through the real item-registration callback.
      # The story encounter owns its reliable native tutorial setting.
      $bag.quantity(:POKEBALL)>0 ? 1 : 0
    end

    def pbFightMenu(index,*)
      t=PaldeaApprovedIntroNative.capture_trace
      t[:damage]+=1
      battler=@battle.battlers.fetch(index)
      best=battler.moves.index { |m| m && m.pp>0 && m.id==:TACKLE }
      best ||= battler.moves.index { |m| m && m.pp>0 && m.damagingMove? }
      PaldeaApprovedIntroNative.need(t[:damage]<35 && best && (yield best),
        "Native tutorial failed to accept a legal move after the last ball")
    end

    def pbItemMenu(index,*)
      t=PaldeaApprovedIntroNative.capture_trace
      targets=@battle.battlers.compact.select { |b| b.index.odd? && !b.fainted? }
      item=GameData::Item.get(:POKEBALL)
      PaldeaApprovedIntroNative.need(index==0 && targets.size==1 && item.battle_use==4 &&
        $bag.quantity(item.id)>0 && t[:throws]<12 && (yield item.id,4,targets.first.index,-1,self),
        "Native Bag rejected the selected Poké Ball")
      t[:throws]+=1
      t[:thrown_in_battle]+=1
    end

    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end

    def pbEndBattle(result)
      PaldeaApprovedIntroNative.capture_trace[:outcomes]<<[result,@battle.decision]
      super
    end
  end

  module RealArvenMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      rival=Array(battle.opponent)
      foes=battle.pbParty(1).compact
      hero=battle.pbParty(0).compact
      test.need(rival.size==1 && rival[0].name=="Arven" && rival[0].trainer_type==PaldeaOpeningArven::TYPE &&
        foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==
          [[:SKWOVET,5,:CHEEKPOUCH,[:TACKLE,:TAILWHIP,:BITE]]] &&
        hero.map(&:species)==[:FUECOCO,:LECHONK] &&
        battle.decision==0 && battle.canLose && battle.captureSuccess.nil?,
        "Wrong native Arven roster: #{foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }.inspect}")
      test.arven_trace[:starts]+=1
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end
    def pbPartyScreen(*)
      raise "Continuation needs a native replacement choice to recover from fainting"
    end
    def pbFightMenu(index,*)
      trace=PaldeaApprovedIntroNative.arven_trace
      moves=@battle.battlers.fetch(index).moves
      selected=[:EMBER,:TACKLE].filter_map { |id| moves.index { |m| m && m.id==id && m.pp>0 } }.first
      PaldeaApprovedIntroNative.need(selected && trace[:moves]<25 && (yield selected),
        "Arven fight did not accept the chosen legal native move")
      trace[:moves]+=1
    end
    def pbEndBattle(result)
      PaldeaApprovedIntroNative.arven_trace[:ends]<<[result,@battle.decision,@battle.pbParty(1).compact.map(&:hp)]
      super
    end
  end

  module GateTeraWitness
    def pbTerastallize(index)
      actor=@battlers.fetch(index)
      before=actor.tera?
      result=super
      if !before && actor.tera?
        PaldeaApprovedIntroNative.need(index.odd? && actor.species==:PAWMI && actor.tera_type==:ELECTRIC,
             "Something other than the Electric Pawmi Terastallized")
        PaldeaApprovedIntroNative.gate_trace[:tera]<<[actor.species,actor.tera_type]
      end
      result
    end
  end

  module RealGateRivalMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      rival=Array(battle.opponent)
      foes=battle.pbParty(1).compact
      hero=battle.pbParty(0).compact
      test.need(rival.size==1 && rival[0].name=="Nemona" && rival[0].trainer_type==PaldeaOpeningMesagozaGate::TYPE &&
        foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==
          [[:SPRIGATITO,8,:OVERGROW,[:SCRATCH,:TAILWHIP,:LEAFAGE,:BITE]],[:PAWMI,9,:STATIC,[:THUNDERSHOCK]]] &&
        foes.last.tera_type==:ELECTRIC && !foes.first.terastal_able? &&
        hero.map(&:species)==[:FUECOCO,:LECHONK] && battle.canLose && battle.captureSuccess.nil?,
        "Wrong native Mesagoza rival roster: #{foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }.inspect}")
      battle.extend(GateTeraWitness)
      test.gate_trace[:starts]+=1
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end
    def pbFightMenu(index,*)
      trace=PaldeaApprovedIntroNative.gate_trace
      moves=@battle.battlers.fetch(index).moves
      selected=[:EMBER,:TACKLE].filter_map { |id| moves.index { |m| m && m.id==id && m.pp>0 } }.first
      PaldeaApprovedIntroNative.need(selected && trace[:moves]<40 && (yield selected),
        "Mesagoza fight did not accept the chosen legal move")
      trace[:moves]+=1
    end
    def pbPartyScreen(index,*)
      hero=@battle.battlers.fetch(index)
      party=@battle.pbParty(index)
      choices=party.each_index.select { |i| i!=hero.pokemonIndex && party[i] && party[i].able? }
      accepted=choices.any? { |i| yield i,self }
      PaldeaApprovedIntroNative.need(accepted,"Native party screen rejected the remaining legal battler")
    end
    def pbEndBattle(result)
      PaldeaApprovedIntroNative.gate_trace[:ends]<<[result,@battle.decision]
      super
    end
  end

  module PlayerTeraWitness
    def pbTerastallize(index)
      actor=@battlers.fetch(index)
      was_tera=actor.tera?
      result=super
      if !was_tera && actor.tera?
        PaldeaApprovedIntroNative.need(index.even? && PaldeaApprovedIntroNative.star_phase==2 &&
             actor.species==:FUECOCO && actor.tera_type==:FIRE,"Unexpected Team Star Tera owner or type")
        PaldeaApprovedIntroNative.star_trace[:tera]<<[actor.species,actor.tera_type]
      end
      result
    end
  end

  module RealStarMenus
    def pbStartBattle(battle)
      super
      test=PaldeaApprovedIntroNative
      phase=test.star_phase
      roster={0=>[:SHROODLE,8,:UNBURDEN,[:SCRATCH,:LEER]],2=>[:YUNGOOS,9,:STAKEOUT,[:TACKLE,:LEER,:BITE]]}.fetch(phase)
      rival=Array(battle.opponent)
      foes=battle.pbParty(1).compact
      hero=battle.pbParty(0).compact
      test.need(rival.size==1 && rival.first.trainer_type==PaldeaOpeningTeamStar::TYPES.fetch(phase) &&
        foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }==[roster] &&
        hero.map(&:species)==[:FUECOCO,:LECHONK] && battle.canLose && battle.captureSuccess.nil? &&
        !foes.first.terastal_able?,
        "Wrong native Team Star rival or rules: #{foes.map { |m| [m.species,m.level,m.ability_id,m.moves.map(&:id)] }.inspect}")
      test.need(!battle.pbCanTerastallize?(0),"Tera incorrectly usable for the first Team Star fight") if phase==0
      battle.extend(PlayerTeraWitness)
      test.star_trace[:starts]<<phase
    end
    def pbCommandMenu(index,*)
      hero=@battle.battlers.fetch(index)
      hero.hp*3<=hero.totalhp*2 && hero.totalhp-hero.hp>=9 && $bag.quantity(:POTION)>0 ? 1 : 0
    end
    def pbItemMenu(index,*)
      hero=@battle.battlers.fetch(index)
      item=GameData::Item.get(:POTION)
      PaldeaApprovedIntroNative.need(item.battle_use==1 && $bag.quantity(item.id)>0 &&
        (yield item.id,1,hero.pokemonIndex,-1,self),"Native Bag rejected the Potion")
      PaldeaApprovedIntroNative.star_trace[:potions]+=1
    end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&animation)
      pbDisplayMessage(line,true,&animation)
    end
    def pbPartyScreen(index,*)
      hero=@battle.battlers.fetch(index)
      party=@battle.pbParty(index)
      choices=party.each_index.select { |i| i!=hero.pokemonIndex && party[i] && party[i].able? }
      PaldeaApprovedIntroNative.need(choices.any? { |i| yield i,self },"No legal native replacement for the Team Star fight")
    end
    def pbFightMenu(index,*)
      trace=PaldeaApprovedIntroNative.star_trace
      hero=@battle.battlers.fetch(index)
      if PaldeaApprovedIntroNative.star_phase==2 && hero.species==:FUECOCO && !hero.tera? &&
         @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
        @battle.pbRegisterTerastallize(index)
      end
      chosen=[:EMBER,:TACKLE].filter_map { |id| hero.moves.index { |m| m && m.id==id && m.pp>0 } }.first
      PaldeaApprovedIntroNative.need(chosen && trace[:moves]<50 && (yield chosen),"Legal native Team Star attack rejected")
      trace[:moves]+=1
    end
    def pbEndBattle(result)
      PaldeaApprovedIntroNative.star_trace[:ends]<<[PaldeaApprovedIntroNative.star_phase,result,@battle.decision,
                                                  @battle.pbParty(1).compact.map(&:hp)]
      super
    end
  end

  module KlawfBattleWitness
    def pbStartBattle(battle)
      super
      phase=PaldeaApprovedIntroNative.klawf_phase
      foes=battle.pbParty(1).compact
      t=foes.first
      PaldeaApprovedIntroNative.need(foes.size==1 && t.species==:KLAWF && t.types==[:ROCK] &&
        t.ability_id==:ANGERSHELL && t.level==16 && PaldeaKlawfNative.titan?(t) &&
        battle.canLose && !battle.canRun,"Unexpected live Titan profile")
      ally=(battle.pbParty(0).compact.any? { |p| p.species==:SHELLDER && p.level==16 &&
                                             p.ability_id==:SKILLLINK })
      PaldeaApprovedIntroNative.need(ally==(phase==:chase) && (phase==:chase ? t.totalhp.even? : true),
                                     "Arven does not match the expected Titan phase")
      PaldeaApprovedIntroNative.klawf_trace[:seen]<<[phase,ally,t.totalhp]
    end
    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(line,&block); pbDisplayMessage(line,true,&block); end
    def pbFightMenu(index,*)
      phase=PaldeaApprovedIntroNative.klawf_phase
      move=(phase==:cliff ? :FALSESWIPE : :CLOSECOMBAT)
      battler=@battle.battlers.fetch(index)
      slot=battler.moves.index { |m| m && m.id==move && m.pp>0 }
      trace=PaldeaApprovedIntroNative.klawf_trace
      PaldeaApprovedIntroNative.need(slot && trace[:moves]<60 && yield(slot),"Titan witness could not queue the real move")
      trace[:moves]+=1
    end
    # Only supply the input to the real chooser that a player would press.
    # Keep the engine target list, selection, registration and damage intact.
    def pbChooseTarget(index, data, *extra)
      test=PaldeaApprovedIntroNative
      target=pbFirstTarget(index,data)
      foe=@battle.battlers[target]
      test.need(test.klawf_phase==:chase && @battle.pbOwnedByPlayer?(index) &&
                data.num_targets==1 && foe && target.odd? && !foe.fainted? &&
                PaldeaKlawfNative.titan?(foe.pokemon),"Expected an active Klawf as the default registered target")
      test.trace_phase("Klawf: confirming selected target in the native doubles menu")
      actual=test.with_klawf_target { super(index,data,*extra) }
      test.need(actual==target,"The selected native target was not Klawf")
      test.klawf_trace[:targets]<<[index,actual]
      actual
    end
    def pbEndBattle(result)
      phase=PaldeaApprovedIntroNative.klawf_phase
      foe=@battle.pbParty(1).compact.first
      PaldeaApprovedIntroNative.klawf_trace[:ended]<<[phase,result,@battle.decision,foe.hp,foe.totalhp]
      super
    end
  end

  module NativeBeachScene
    def create_battle_scene
      scene=super
      if PaldeaApprovedIntroNative.klawf_phase
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native Titan scene missing")
        scene.extend(KlawfBattleWitness)
      elsif PaldeaApprovedIntroNative.battle_scope?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native battle scene missing")
        scene.extend(RealBattleMenus)
      elsif PaldeaApprovedIntroNative.arven_scope?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native Arven battle scene missing")
        scene.extend(RealArvenMenus)
      elsif PaldeaApprovedIntroNative.gate_scope?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native Mesagoza rival scene missing")
        scene.extend(RealGateRivalMenus)
      elsif !PaldeaApprovedIntroNative.star_phase.nil?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native Team Star scene missing")
        scene.extend(RealStarMenus)
      elsif PaldeaApprovedIntroNative.capture_scope?
        PaldeaApprovedIntroNative.need(scene.is_a?(Battle::Scene),"Native tutorial battle scene missing")
        scene.extend(RealCatchMenus)
      end
      scene
    end
  end

  def self.need(check,msg)
    raise msg unless check
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.flags(state)
    if !FACTS.key?(state)
      orient=PaldeaAcademyOrientation
      seen=orient.current($PokemonGlobal).keys.map(&:to_s)
      need(seen==ACADEMY_PHASES.first(@lessons),"Academy prerequisites or persisted room order: #{state} #{seen.inspect}")
      need(PaldeaTreasureHunt.stage($PokemonGlobal)==@hunt_stage,"Treasure Hunt progressed early or lost its briefing")
      need($bag.quantity(:STARDUST)==@stardust_base+(@lessons>=3 ? 1 : 0),"Poeira Estelar count changed twice")
      state="welcome"
    end
    rows=PaldeaOpeningStarter.current_state($PokemonGlobal)
    now=%w[mom_met gear_ready intro].map { |k| rows[k]==true }
    need(now==FACTS.fetch(state),"Intro facts are #{now.inspect}, expected #{state} at #{pos.inspect}")
    star_step={"star1"=>1,"star2"=>2,"star3"=>3,"welcome"=>3}.fetch(state,0)
    gate=state=="rival" || star_step>0
    clinic=gate || %w[clinic healed].include?(state)
    arven=clinic || %w[arven viewed].include?(state)
    progress=arven ? 4 : {"g1"=>1,"g2"=>2,"g3"=>3,"rescued"=>4,"swift"=>4}.fetch(state,0)
    cove=%w[cove fed].include?(state) || progress>0
    fed=cove && state!="cove"
    lesson=cove || %w[tutorial caught].include?(state)
    captured=rows[PaldeaOpeningCapture::DONE]==true && rows[PaldeaOpeningCapture::CAUGHT]==true
    finished_farewell=lesson || state=="gift"
    has_dex=finished_farewell || state=="beach"
    chosen=has_dex || state=="partner"
    fact=PaldeaOpeningStarter::Fact.fact_species(rows)
    hero=$player.party
    party_ok=chosen ? (hero.size==(lesson && captured ? 2 : 1) && hero[0].species==:FUECOCO && (has_dex ? hero[0].level>=5 : hero[0].level==5)) : hero.empty?
    need(fact==(chosen ? "FUECOCO" : nil) && party_ok,
         "Unexpected native starter award at #{pos.inspect}: #{fact.inspect}")
    if has_dex
      need(%w[win loss].include?(rows["nemona_beach_result"]) && rows["nemona_beach_dex"]==true &&
           $player.has_pokedex && $player.pokedex.owned?(:FUECOCO) && (lesson || hero[0].hp==hero[0].totalhp) &&
           (rows["mom_farewell"]==true)==finished_farewell,"Native beach state mismatch at #{pos.inspect}: "+
           "rows=#{rows.inspect}; dex=#{$player.has_pokedex.inspect}/#{$player.pokedex.owned?(:FUECOCO).inspect}; "+
           "hp=#{hero[0].hp}/#{hero[0].totalhp}; trace=#{@battle_trace.inspect}; "+
           "sprigatito_abilities=#{GameData::Species.get(:SPRIGATITO).abilities.inspect}; "+
           "debug=#{$DEBUG.inspect}; dialogues=#{@messages.last(3).inspect}")
    else
      need(!rows["nemona_beach_result"] && !rows["nemona_beach_dex"] && !rows["mom_farewell"],
           "Beach or farewell ran too early")
    end
    @pre_gift=rewards if state=="beach"
    if finished_farewell
      p,l,cash=@pre_gift
      registered=GameData::Item.get(PaldeaOpeningFarewell::ITEM)
      current=rewards
      # The exact one-time cash is already checked at both sides of the
      # gate before a wild battle can invoke the donor's reward mechanics.
      need(l==0 && current.first(2)==[p+5-@star_trace.fetch(:potions),fed ? 0 : 1] && (lesson || current[2]==cash+10000) &&
           registered.is_key_item? && registered.has_flag?("PaldeaOpeningLunch"),
           "Farewell reward duplicated, incomplete, or not regional: #{current.inspect}")
      @after_gift_cash=cash+10000
    end
    need(captured,"Requested tutorial capture was not completed: #{@capture_trace.inspect}; "+
         "party=#{hero.map { |m| [m.species,m.level,m.hp] }.inspect}; "+
         "balls=#{$bag.quantity(:POKEBALL)}; #{rows.inspect}; #{@messages.last(6).inspect}") if state=="caught" || cove
    if cove
      expected=fed ? "KORAIDON" : nil
      need(PaldeaOpeningCove.companion($PokemonGlobal)==:KORAIDON &&
           (PaldeaOpeningCove.fed?($PokemonGlobal)==true)==fed &&
           rows[PaldeaOpeningCove::ACTOR]==expected,"Version or sandwich state inconsistent")
      if $game_map.map_id==8028
        actor=$game_map.events.values.find { |e| e.name==PaldeaOpeningCove::NAME }
        need(actor && actor.character_name=="PaldeaQACove_KORAIDON" &&
             $game_self_switches[[8028,actor.id,"A"]] && !$game_self_switches[[8028,actor.id,"B"]],
             "Unexpected cove actor or version flags")
      end
    end
    phase=rows.fetch(PaldeaOpeningGrotto::FIELD,0)
    need(phase==progress,"Grotto story phase #{phase}, expected #{progress}")
    if $game_map.map_id==8029
      actors=$game_map.events.values.select { |e| PaldeaOpeningGrotto::ROLES.first(3).include?(e.name) }
      need(actors.size==3 && actors.all? { |e|
        cleared=PaldeaOpeningGrotto::ROLES.index(e.name)<progress
        !!$game_self_switches[[8029,e.id,"A"]]==cleared && (!!e.character_name.to_s.empty?)==cleared
      },"First three native Grotto blockers did not clear in order")
    end
    @prior_tm=$bag.quantity(PaldeaOpeningLedge::TM) if state=="rescued"
    if state=="swift" || arven
      need(PaldeaOpeningLedge.complete?($PokemonGlobal) && $bag.quantity(PaldeaOpeningLedge::TM)==@prior_tm+1 &&
           GameData::Item.get(PaldeaOpeningLedge::TM).move==:SWIFT,"Swift was not given once")
    else
      need(!rows[PaldeaOpeningLedge::GIFT],"Swift was awarded before the ledge")
    end
    if arven
      key=PaldeaOpeningArven::KEYS.fetch(:KORAIDON)
      other=PaldeaOpeningArven::KEYS.fetch(:MIRAIDON)
      item=GameData::Item.get(key)
      need(PaldeaOpeningArven.finished?($PokemonGlobal) && $bag.quantity(key)==1 &&
           $bag.quantity(other)==0 && item.is_key_item? && item.has_flag?("PaldeaArvenCompanionBall") &&
           (PaldeaOpeningLighthouse.viewed?($PokemonGlobal)==true)==(clinic || state=="viewed"),
           "Arven's unique companion ball or lookout state missing")
    else
      need(!rows[PaldeaOpeningArven::BALL] && !rows[PaldeaOpeningLighthouse::VIEWED],
           "Arven or lookout occurred before the proven gate")
    end
    town=PaldeaOpeningLosPlatos
    expected_materials={"MANKEY_FUR"=>10,"RALTS_DUST"=>10,"WOOPER_SLIME"=>10}
    if clinic
      need(town.visited?($PokemonGlobal) && town.wallet(rows)==[5000,expected_materials],
           "Los Platos did not grant its local LP and materials exactly once")
      if state=="healed"
        need(hero.all? { |m| m.hp==m.totalhp && m.status==:NONE && m.moves.all? { |z| z.pp==z.total_pp } },
             "Pokémon Center did not restore native HP, status and PP")
      end
    else
      need(!rows[town::TUTORIAL] && town.wallet(rows)==[0,{}],"Local reward applied before Los Platos tutorial")
    end
    gate_core=PaldeaOpeningMesagozaGate
    if gate
      won=rows[gate_core::RESULT]=="win"
      need(gate_core.ready?($PokemonGlobal) && (rows[gate_core::GIFT]==true)==won &&
           $bag.quantity(:REVIVE)==@before_revives+(won ? 3 : 0),
           "Mesagoza gate or outcome-specific Revive count disagrees")
    else
      need(!rows[gate_core::RESULT] && !rows[gate_core::GIFT],"Mesagoza rival finished too early")
    end
    star=PaldeaOpeningTeamStar
    academy=PaldeaOpeningAcademy
    need(rows.fetch(star::STEP,0)==star_step &&
         $bag.quantity(:TERAORB)==(star_step>=2 ? 1 : 0) &&
         (academy.welcomed?($PokemonGlobal)==true)==(state=="welcome"),
         "Wrong ordered Team Star, Tera Orb or Academy state")
    if star_step>=1 && $game_map.map_id==8002
      gone=star::NPC.first(star_step)
      gone=gone+[PaldeaOpeningStarField::PENNY] if star_step==3
      map_actors=$game_map.events.values.select { |e| gone.include?(e.name) }
      need(map_actors.size==gone.size && map_actors.all? { |e|
        e.character_name.to_s.empty? && $game_self_switches[[8002,e.id,"A"]]
      },"Cleared Team Star actors did not hide natively")
    end
    if lesson
      need(rows[PaldeaOpeningCapture::READY]==true,"Tutorial didn't grant the initial Poké Balls")
      if captured
        retry_balls=@messages.count(CATCH_TALK[2])
        outcomes=@capture_trace.fetch(:outcomes)
        need(hero[1].species==:LECHONK && (arven ? hero[1].level>=3 : hero[1].level==3) && $player.pokedex.owned?(:LECHONK) &&
             @capture_trace.fetch(:starts)==outcomes.size && outcomes.count([4,4])==1 &&
             @capture_trace.fetch(:throws)==1 && @capture_trace.fetch(:starts)==1 && @capture_trace.fetch(:dex_back)==1 &&
             $bag.quantity(:POKEBALL)==@pre_capture_balls+15+retry_balls-@capture_trace.fetch(:throws),
             "Capture, ownership, or exact bag expenditure/payout is inconsistent: #{@capture_trace.inspect}")
      end
    end
    if $game_map.map_id==8000
      actors=$game_map.events.values.select { |e| PaldeaOpeningStarter::ACTORS.include?(e.name) }
      need(actors.map(&:name).sort==PaldeaOpeningStarter::ACTORS.sort &&
           actors.all? { |e| !!$game_self_switches[[8000,e.id,"A"]]==chosen },
           "Starter actors did not retain the expected visibility state")
      need(actors.all? { |e| e.character_name.to_s.empty? },
           "Claimed starter still exposes its action sprite") if chosen
    end
  end

  def self.frame
    Graphics.update
    Input.update
    $scene.update
  end

  def self.wait_engine
    limit=System.uptime+((@battle_armed || @capture_armed || @arven_armed || @gate_rival_armed || !@star_phase.nil? || @klawf_phase) ? 150 : 7)
    idle=0
    loop do
      frame
      event_queued=$game_map.events.values.any? { |event| event.starting }
      stopped=!($game_player.moving? || $game_player.jumping? || $game_temp.player_transferring ||
                pbMapInterpreter.running? || event_queued)
      idle=stopped ? idle+1 : 0
      return if idle>=2
      need(System.uptime<limit,"Native queue timed out near #{pos.inspect}")
    end
  end

  def self.motion(d)
    need(!$DEBUG && !$game_player.through && !pbMapInterpreter.running? &&
         $game_player.passable?($game_player.x,$game_player.y,d),"Native path obstructed at #{pos.inspect}, #{d}")
    $game_player.move_generic(d,true)
    wait_engine
  end

  def self.reopen(saves,expected)
    before=PaldeaOpeningStarter.current_state($PokemonGlobal).dup
    names=Dir.children(saves)
    legal=SaveData::AUTO_SLOTS.map { |slot| slot+".rxdata" }
    automatic=names-["QA.rxdata"]
    need(SaveData::FILE_PATH==File.join(saves,"QA.rxdata") &&
         automatic.include?("Auto 1.rxdata") && (automatic-legal).empty? &&
         names.all? { |name| File.file?(File.join(saves,name)) && !File.symlink?(File.join(saves,name)) &&
                               File.size(File.join(saves,name))>64 },
         "Unexpected disposable save slot: #{names.inspect}")
    auto_snapshot=automatic.to_h { |name| [name,File.binread(File.join(saves,name))] }
    SaveData.save_to_file(SaveData::FILE_PATH)
    need(File.file?(SaveData::FILE_PATH) && File.size(SaveData::FILE_PATH)>64,"No native file written")
    old_global=$PokemonGlobal
    count=@messages.length
    data=SaveData.read_from_file(SaveData::FILE_PATH)
    $scene.send(:dispose)
    SaveData.mark_values_as_unloaded
    Game.load(data)
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    need(!$PokemonGlobal.equal?(old_global) && pos==expected && @messages.length==count &&
         PaldeaOpeningStarter.current_state($PokemonGlobal)==before && auto_snapshot.all? { |name,bytes| File.binread(File.join(saves,name))==bytes },
         "Intro didn't survive a true save/reload or overwrote its auto slot")
    flags("welcome")
  end

  def self.run
    profile=File.realpath(ENV.fetch("PALDEA_NATIVE_PROFILE"))
    nonce=ENV.fetch("PALDEA_NATIVE_NONCE")
    saves=File.realpath(File.join(profile,"saves"))
    need(File.basename(profile)=="paldea-native-profile" && nonce.match?(/\A[0-9a-f]{24}\z/) &&
         File.dirname(saves).downcase==profile.downcase && Dir.empty?(saves),"Not a throwaway Windows profile")
    {FILE_PATH:File.join(saves,"QA.rxdata"),SAVE_DIR:saves}.each do |name,value|
      SaveData.send(:remove_const,name) if SaveData.const_defined?(name,false)
      SaveData.const_set(name,value.freeze)
    end
    System.define_singleton_method(:data_directory) { saves }
    load "Data/paldea-native-raster.rb"
    Spriteset_Map.prepend(PaldeaApprovedRasterQA)
    load "Data/paldea-native-paldea-opening-starter.rb"
    Object.prepend(AutoClose)
    BattleCreationHelperMethods.singleton_class.prepend(NativeBeachScene)
    PokemonPokedexInfo_Scene.prepend(NativeCatchDexBrief)
    Input.singleton_class.prepend(DexBackInput)
    @messages=[]
    @desk_actions=[]
    @dorm_choices=[]
    @lessons=0
    @hunt_stage=nil
    @battle_trace={starts:0,moves:0,finished:[]}
    @arven_trace={starts:0,moves:0,ends:[]}
    @gate_trace={starts:0,moves:0,ends:[],tera:[]}
    @star_trace={starts:[],moves:0,ends:[],tera:[],potions:0}
    @capture_trace={starts:0,throws:0,damage:0,outcomes:[],rolls:[],throw_engine:[],dex_back:0}
    rows=File.binread(File.join(profile,"intro.tsv")).lines.map { |s| s.chomp.split("\t") }
    need(rows.count { |r| r.first=="action" }==92 && rows.count { |r| r.first=="touch" }==23 &&
         rows.count { |r| r.first=="save" }==5,"Incomplete verified itinerary")
    SaveData.initialize_bootup_values
    # Adjust only the entry coordinates of this isolated New Game. No story flags, inventory or party fabricated.
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=8027,13,13
    Game.start_new
    $DEBUG=false
    need(pos==[8027,13,13] && $player.party.empty?,"New Game did not begin upstairs with an empty party")
    flags("none")
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    wait_engine
    walked=triggers=loaded=0
    rows.each do |op,*cols|
      File.binwrite(File.join(profile,"stage.txt"),"#{op} #{pos.inspect} #{cols.inspect}")
      case op
      when "walk"
        d,*expected=cols.map { |s| Integer(s,10) }
        motion(d)
        need(pos==expected,"Missed native route waypoint #{expected.inspect}, got #{pos.inspect}")
        walked+=1
      when "action","touch"
        d,mid,x,y,owner,eid,ex,ey=cols.first(8).map { |s| Integer(s,10) }
        label,state=cols.last(2)
        e=$game_map.events[eid]
        dx,dy=DELTA.fetch(d)
        need($game_map.map_id==owner && [$game_player.x+dx,$game_player.y+dy]==[ex,ey] &&
             e && [e.x,e.y]==[ex,ey] && e.name==label && e.trigger==(op=="action" ? 0 : 1),
             "Fixture did not target the deployed event #{label}")
        @choice_prompt={"declined"=>"Quer escolher Quaxly?","partner"=>"Quer escolher Fuecoco?"}[state] if owner==8000 && PaldeaOpeningStarter::ACTORS.include?(label)
        @battle_armed=(label==PaldeaOpeningBeachBattle::NAME)
        if label==PaldeaOpeningCovePath::DESCENT
          @cove_choice=[VERSION_PROMPT,0]
        elsif label==PaldeaOpeningCove::NAME
          @cove_choice=[FOOD_PROMPT,state=="fed" ? 0 : 1]
        elsif label==PaldeaOpeningLedge::DROP && state=="swift"
          @cove_choice=[DROP_PROMPT,0]
        elsif label==PaldeaOpeningLighthouse::TOP && state=="arven"
          @cove_choice=[UP_PROMPT,0]
        elsif label==PaldeaOpeningLighthouse::DOWN && state=="viewed"
          @cove_choice=[DOWN_PROMPT,0]
        elsif label=="Paldea: round the south Center toward the bridge [QA]"
          @cove_choice=[ROUND_PROMPT,0]
        end
        if state.start_with?("desk_")
          need(label==PaldeaAcademyTravel::DESK,"Fixture menu targeted the wrong event")
          @academy_menu=state
          @stardust_base||=$bag.quantity(:STARDUST)
        end
        if label==PaldeaAcademyOrientation::SCENES[:dorm] && %w[dorm_cancel done_dorm].include?(state)
          @dorm_pick=(state=="dorm_cancel" ? 1 : 0)
        end
        star_index=PaldeaOpeningTeamStar::NPC.index(label)
        @star_phase=[0,2].include?(star_index) ? star_index : nil
        @gate_rival_armed=(label==PaldeaOpeningMesagozaGate::NAME)
        @before_revives||=$bag.quantity(:REVIVE) if @gate_rival_armed
        nursing=(label==PaldeaOpeningLosPlatos::NURSE)
        if nursing
          @clinic_choice=(state=="healed" ? 1 : 2)
          prior_condition=party_condition
          need($player.party.any? { |m| m.hp<m.totalhp || m.status!=:NONE || m.moves.any? { |z| z.pp<z.total_pp } },
               "The incoming party had no natural pre-heal evidence")
        end
        @arven_armed=(label==PaldeaOpeningArven::NAME)
        @capture_armed=(label==PaldeaOpeningCapture::NPC)
        @pre_capture_balls||=$bag.quantity(:POKEBALL) if @capture_armed
        phase=PaldeaKlawfTrial::LABELS.key(label)
        restore_titan_party=nil
        if [:cliff,:chase].include?(phase)
          restore_titan_party=$player.party.dup
          fixture=Pokemon.new(:SCYTHER,45)
          fixture.moves.clear
          fixture.learn_move(phase==:cliff ? :FALSESWIPE : :CLOSECOMBAT)
          need(fixture.moves.length==1,"Could not create disposable Klawf party")
          $player.party.replace([fixture])
          @klawf_phase=phase
        end
        @herba_choice=(state=="herba_cancel" ? 1 : 0) if %w[herba_cancel herba_accept].include?(state)
        if op=="action"
          $game_player.turn_generic(d)
          need($game_player.check_event_trigger_there([0]),"Native interact didn't queue #{label}")
          wait_engine
        else
          motion(d)
        end
        if restore_titan_party
          $player.party.replace(restore_titan_party)
          @klawf_phase=nil
        end
        if @herba_choice
          need(PaldeaKlawfTrial.dash_unlocked?($PokemonGlobal)==(@herba_choice==0),
               "Sweet Herba gate or Dash ledger did not match the chosen meal")
          @herba_choice=nil
        end
        if @star_phase
          phase=@star_phase
          retries=0
          while @star_trace[:ends].last&.first(3)==[phase,2,2]
            retries+=1
            need(retries<=3 && PaldeaOpeningStarter.current_state($PokemonGlobal).fetch(PaldeaOpeningTeamStar::STEP,0)==phase &&
                 $player.party.all? { |m| m.hp==m.totalhp } && !$game_self_switches[[owner,eid,"A"]],
                 "Team Star rematch failed / unlocked early: #{@star_trace.inspect}")
            $game_player.turn_generic(d)
            need($game_player.check_event_trigger_there([0]),"Could not trigger native Team Star rematch")
            wait_engine
          end
        end
        @battle_armed=@capture_armed=@arven_armed=@gate_rival_armed=false
        @star_phase=nil
        need(pos==[mid,x,y],"Transfer for #{label} reached #{pos.inspect}, expected #{[mid,x,y].inspect}")
        need(@choice_prompt.nil? && @cove_choice.nil? && @clinic_choice.nil?,"Native event did not present its expected choice")
        need(party_condition==prior_condition,"Declined nurse still changed the party") if nursing && state=="clinic"
        need(@academy_menu.nil? && @dorm_pick.nil?,"Native Academy choice was not consumed")
        phase=PaldeaAcademyOrientation::SCENES.key(label)
        if phase && state=="done_#{phase}"
          @lessons=[@lessons,ACADEMY_PHASES.index(phase.to_s)+1].max
        end
        @hunt_stage=state.to_sym if %w[announcement invitations].include?(state)
        flags(state)
        triggers+=1
      when "save"
        flags("welcome")
        reopen(saves,cols.map { |s| Integer(s,10) })
        loaded+=1
      else
        raise "Unknown fixture step"
      end
    end
    flags("invitations")
    need(@desk_actions==%w[desk_cancel desk_homeroom desk_staff desk_cafeteria desk_director desk_dorm desk_schoolyard desk_schoolyard] &&
         @dorm_choices==[1,0] && @lessons==5 && @hunt_stage==:invitations,"Academy menu actions were incomplete")
    need(!klawf_trace[:targets].empty? && klawf_trace[:targets].all? { |user, target| user.even? && target.odd? },
         "Klawf rematch did not pass through the live target menu")
    verdict=PaldeaOpeningStarter.current_state($PokemonGlobal).fetch("nemona_beach_result")
    native_code=verdict=="win" ? 1 : 2
    finished=@battle_trace.fetch(:finished)
    need(@battle_trace.fetch(:starts)==1 && @battle_trace.fetch(:moves)>0 && finished.size==1 &&
      finished[0].first(2)==[native_code,native_code] &&
      (verdict=="win" ? finished[0][3]==[0] : finished[0][2]==[0]),
      "The live battle did not resolve naturally exactly once: #{finished.inspect}")
    need(@arven_trace.fetch(:starts)==1 && @arven_trace.fetch(:moves)>0 &&
         @arven_trace.fetch(:ends)==[[1,1,[0]]],"Native Arven fight did not end in a real unique victory: #{@arven_trace.inspect}")
    gate_result=PaldeaOpeningStarter.current_state($PokemonGlobal).fetch(PaldeaOpeningMesagozaGate::RESULT)
    gate_code=gate_result=="win" ? 1 : 2
    need(@gate_trace.fetch(:starts)==1 && @gate_trace.fetch(:moves)>0 &&
         @gate_trace.fetch(:ends)==[[gate_code,gate_code]] && @gate_trace.fetch(:tera)==[[:PAWMI,:ELECTRIC]],
         "Native gate battle or Pawmi Tera witness mismatch: #{@gate_trace.inspect}")
    gate_lines=MESAGOZA_LINES.first(2)+[MESAGOZA_LINES.fetch(gate_result=="win" ? 2 : 3)]
    ends=@star_trace.fetch(:ends)
    wins=ends.select { |entry| entry[1]==1 }
    losses=ends.reject { |entry| entry[1]==1 }
    retry_lines=losses.length
    need(@star_trace.fetch(:starts)==ends.map(&:first) && ends.map(&:first)==ends.map(&:first).sort &&
         @star_trace.fetch(:moves)>0 && wins==[[0,1,1,[0]],[2,1,1,[0]]] &&
         losses.all? { |x| [0,2].include?(x[0]) && x[1,2]==[2,2] && x[3].first>0 } &&
         @messages.count(STAR_RETRY)==retry_lines &&
         @star_trace.fetch(:tera)==[[:FUECOCO,:FIRE]],"Two genuine Team Star wins and Fire Tera required: #{@star_trace.inspect}")
    before_lesson=["Fale com sua mãe primeiro.",*[:mom,:gear,:clavell].map { |k| PaldeaOpeningIntro::LINES.fetch(k) },
                   GATE_BLOCKED,*CHOICES.keys,*BEACH_TALK,MOM_GIFT]
    lesson=@messages.drop(before_lesson.length).first(2)
    need(@messages.count(BLOCKED_PROVINCE)==1,"Provincial departure was not blocked before the briefing")
    trace=klawf_trace
    cliff,second=trace[:ended]
    need(trace[:seen].map { |v| v.first(2) }==[[:cliff,false],[:chase,true]] && trace[:ended].length==2 &&
         cliff.first(3)==[:cliff,1,1] && cliff[3]>0 && cliff[3]*10<=cliff[4] &&
         second.first(4)==[:chase,1,1,0] && trace[:moves]>0 &&
         PaldeaKlawfTrial.dash_unlocked?($PokemonGlobal) &&
         @messages.select { |line| KLAWF_LINES.include?(line) }==KLAWF_LINES,
         "Titan did not retreat at positive HP, win with Arven, or persist the meal: #{trace.inspect}")
    normal=@messages.reject { |line| line==BLOCKED_PROVINCE || KLAWF_LINES.include?(line) }
    need(@messages.first(before_lesson.length)==before_lesson &&
         lesson.first==CATCH_TALK[0] && lesson.last==CATCH_TALK[1] &&
         lesson.count(CATCH_TALK[0])==1 && lesson.count(CATCH_TALK[1])==1 &&
         lesson.all? { |line| CATCH_TALK.include?(line) } && normal.last(35+TREASURE_TALK.length+2*retry_lines).reject.with_index { |line,i|
           line==STAR_RETRY || (i>0 && ["Recruta: Ei, não se meta no recrutamento da Equipe Star!","Recruta: Agora é a minha vez!"].include?(line) &&
                                normal.last(35+TREASURE_TALK.length+2*retry_lines)[i+1]==STAR_RETRY)
         }==COVE_DIALOGUE+GROTTO_DIALOGUE+LIGHTHOUSE_DIALOGUE+CLINIC_LINES+gate_lines+ACADEMY_LINES+TREASURE_TALK &&
         walked>30 && triggers==115 && loaded==5 && Dir.children(saves).include?("QA.rxdata"),
         "Incomplete native sequence: #{@messages.inspect} #{walked}/#{triggers}/#{loaded}")
    line=[nonce,MARKER,walked,triggers,loaded,@messages.length,retry_lines,verdict,@battle_trace.fetch(:moves),@capture_trace.fetch(:starts),@capture_trace.fetch(:throws),$player.money-@after_gift_cash,gate_result,@gate_trace.fetch(:moves)].join("\t")
    File.binwrite("Data/paldea-native-intro-witness.tsv",line+"\n")
    puts "#{MARKER} #{walked} #{triggers} #{loaded} #{verdict}"
  end
end
