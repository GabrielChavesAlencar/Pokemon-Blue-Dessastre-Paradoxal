# Exact project quiz, reached by native doors and Action Button in the 1F proposal.
module JohtoGoldenrodRadioCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  CORRECT=[1,1,0].freeze

  def self.need(ok,msg); O.require!(ok,"Goldenrod Radio QA: #{msg}"); end
  def self.active?; @active==true; end
  def self.menu; @menu; end
  def self.messages; @messages; end
  def self.answers; @answers; end
  def self.record; @record; end

  module StoryWitness
    def radio_quiz
      q=JohtoGoldenrodRadioCheck
      return super unless q.active?
      prior=progress["ilex_passed"]==true
      choices_before=q.menu.size
      result=super
      q.record << [prior,result,progress["goldenrod_radio_quiz"]==true,q.menu.size-choices_before]
      result
    end

    def pbMessage(text,*args)
      q=JohtoGoldenrodRadioCheck
      return super unless q.active?
      if args.empty?
        q.messages << text.to_s
        return nil
      end
      idx=q.menu.size
      expected=BlueJohtoGoldenrod::RADIO_QUESTIONS.fetch(idx)
      question,options,_=expected
      q.need(text==_INTL(question) && args==[options+[_INTL("Voltar")],options.length] &&
             q.answers.size>0,"Pergunta/botão não é a opção exata do roteiro regional")
      choice=q.answers.shift
      q.need(choice.is_a?(Integer) && (0...options.length).cover?(choice),"Seleção de QA inválida")
      q.menu << choice
      choice
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=250 && lines.length==4 && lines[0]=="JOHTO_GOLDENROD_RADIO_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire de rádio inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.cross(scene,src,xy,dst,arrival,facing)
    ev=$game_map.events.fetch(1)
    need(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dst,*arrival,facing,0],
         "Soleira de Rádio não contém a transferência revisada")
    row=O.cross(scene,{"source"=>src,"event"=>1,"threshold"=>xy,"destination"=>dst,"arrival"=>arrival},dry:true)
    need($game_player.direction==facing,"Direção da chegada alterada")
    row
  end

  def self.talk(room,answers)
    at=[room,13,13]
    ev=$game_map.events.fetch(2)
    need(O.position==at && [ev.x,ev.y]==[13,12] && ev.trigger==0 && !ev.through &&
         ev.character_name=="NPC_DPP_PokeMart_Woman" && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==["BlueJohtoGoldenrod.radio_quiz"] && !ev.starting && !pbMapInterpreter.running?,
         "Funcionária não é o ator físico do quiz")
    @answers=answers.dup; @menu=[]; @messages=[]
    before=@record.size
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão não selecionou a funcionária")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
         "Interpretador não iniciou o quiz real")
    timeout=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<timeout,"Evento não terminou ou pediu transferência")
      Graphics.update
    end
    need(O.position==at && @answers.empty? && @menu==answers && @record.size==before+1 && !ev.starting,
         "Roteiro não consumiu as seleções em ordem ou mudou posição")
    O.position
  end

  def self.run(cfg,result)
    token,(_,city,room)=decode_config(File.binread(cfg,251))
    home=[city,26,31]
    stance=[room,13,13]
    File.binwrite(PHASE,"GOLDENROD_RADIO_WALK_TO_TOWER")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !defined?(BlueMusic) && !$DEBUG,
         "O ensaio não começa na calçada já comprovada")
    %w[registry regions pilot].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback de música opcional fora da revisão")
    original=BlueJohtoGoldenrod.method(:radio_quiz)
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    need(BlueJohtoGoldenrod.method(:radio_quiz).super_method==original &&
         BlueJohtoGoldenrod::RADIO_QUESTIONS.map { |q| q.fetch(2) }==CORRECT,"Quiz não corresponde ao roteiro real")
    @active=true; @record=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         ($player.autosave_steps||0)==0 && $player.party.empty?,"Novo perfil não está isolado")
    state=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=state
    flags=BlueJohtoGoldenrod.progress
    need(flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Região já contém progressão")
    bag=Marshal.dump($bag)
    badge_array=$player.badges.dup
    money=$player.money
    distance=$stats.distance_walked
    care=$PokemonGlobal.day_care
    care_start=care.step_counter
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    initial=O.position
    entered=cross(scene,city,[21,16],room,[2,13],8)
    need($game_map.name=="Goldenrod Radio Tower 1F Regional QA" && [$game_map.width,$game_map.height]==[25,17],
         "Fachada não abre para o lobby proposto")
    legs=[entered["steps"],O.dry_walk(stance)]

    File.binwrite(PHASE,"GOLDENROD_RADIO_LOCK_NO_ILEX")
    first=talk(room,[])
    need(@record==[[false,false,false,0]] && @messages.empty? && flags.empty?,
         "Quiz abriu antes da saída de Ilex")
    # V9 receipt proved only this logical prerequisite. This replay still
    # physically exercises the quiz, without replaying the prior corridor.
    flags["ilex_passed"]=true
    File.binwrite(PHASE,"GOLDENROD_RADIO_WRONG_ANSWER")
    talk(room,[0])
    wrong=@menu.dup
    need(@record.last==[true,false,false,1] && flags=={"ilex_passed"=>true} &&
         @messages==["Radio Tower: tente novamente quando quiser."],"Erro concedeu progresso ou não retornou")
    File.binwrite(PHASE,"GOLDENROD_RADIO_CORRECT_QUESTIONS")
    talk(room,CORRECT)
    correct=@menu.dup
    need(@record.last==[true,true,true,3] &&
         @messages==["Radio Tower: acertou! Pode visitar o Ginasio de Goldenrod."] &&
         flags=={"ilex_passed"=>true,"goldenrod_radio_quiz"=>true},"Três respostas não concluíram o quiz uma vez")

    left=cross(scene,room,[2,14],city,[21,17],2)
    legs << left["steps"]
    File.binwrite(PHASE,"GOLDENROD_RADIO_REVISIT")
    legs << cross(scene,city,[21,16],room,[2,13],8)["steps"]
    legs << O.dry_walk(stance)
    revisit=talk(room,[])
    need(@record==[[false,false,false,0],[true,false,false,1],[true,true,true,3],[true,false,true,0]] &&
         @messages==["Radio Tower: voce ja passou no quiz regional!"],
         "Visita não reteve quiz ou permitiu concluir de novo")
    File.binwrite(PHASE,"GOLDENROD_RADIO_RETURN_STREET")
    legs << cross(scene,room,[2,14],city,[21,17],2)["steps"]
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    steps=[audit[:steps],audit[:walk],$player.autosave_steps,$stats.distance_walked-distance]
    need(legs==[28,11,12,1,11,12,27] && O.position==home && steps==[102,102,102,102] &&
         [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]],
         "Caminhada fora da fachada/limites: trechos=#{legs.inspect}, passos=#{steps.inspect}")
    need($PokemonGlobal.blue_regions.equal?(state) && flags=={"ilex_passed"=>true,"goldenrod_radio_quiz"=>true} &&
         BlueRegions.local_achievements(state,"JOHTO").empty? && $player.badges==badge_array &&
         $player.party.empty? && $player.money==money && Marshal.dump($bag)==bag &&
         care.equal?($PokemonGlobal.day_care) && care.count==0 && care.egg_generated==false &&
         care.step_counter==(care_start+102)%256 && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count],"O quiz alterou recompensa, dinheiro, insígnias ou saves")
    bits=@record.flatten.map { |v| v.is_a?(Integer) ? v : (v ? 1 : 0) }
    data=[initial,legs,[*entered["touched"],*entered["arrived"]],first,bits,[*wrong,*correct],
          [*left["touched"],*left["arrived"]],revisit,O.position,
          [audit[:steps],audit[:walk],audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_GOLDENROD_RADIO_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
