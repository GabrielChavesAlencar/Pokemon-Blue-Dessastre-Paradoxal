# Academy conversations, using the actual story dependencies, not map activation.
module PaldeaAcademyOrientation
  H=PaldeaOpeningAcademy
  A=H::A
  F=H::F
  MAP=8031
  STATE="paldea_academy_orientation".freeze
  SCENES={
    homeroom:"Paldea: Jacq first homeroom [QA]",
    staff:"Paldea: Nemona and La Primera in the staff room [QA]",
    cafeteria:"Paldea: Arven and Cassiopeia in the cafeteria [QA]",
    director:"Paldea: professor briefing in Clavell office [QA]",
    dorm:"Paldea: first night in the Academy dorm [QA]",
  }.freeze
  PRE={homeroom:[],staff:[:homeroom],cafeteria:[:homeroom],director:[:staff,:cafeteria],dorm:[:director]}.freeze

  def self.current(global)
    h=A.current_state(global).fetch(STATE,{})
    raise ArgumentError,"Unknown academy orientation state" unless h.is_a?(Hash) &&
        h.keys.all? { |k| SCENES.key?(k) } && h.values.all? { |v| v==true }
    h
  end

  def self.eligible?(global,phase)
    return false unless H.welcomed?(global) && PRE.key?(phase)
    prior=current(global)
    PRE.fetch(phase).all? { |r| prior[r]==true }
  end

  def self.rested?(global)
    eligible?(global,:dorm) && current(global)[:dorm]==true
  end

  def self.record(global:,map:,event:,id:,phase:,present:,reward:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,SCENES[phase])
    return :earlier_scene_required unless eligible?(global,phase)
    now=current(global)
    return :already_seen if now[phase]==true
    return :busy if @locked
    school=H.edition(global)
    return :missing_edition unless school
    @locked=true
    begin
      prior=A.current_state(global)
      return :postponed unless present.call(phase,school)==true && A.current_state(global)==prior
      return :reward_pending unless reward.call(phase)==true
      global.instance_variable_set(A::STORE,prior.merge(STATE=>now.merge(phase=>true).freeze).freeze)
      :recorded
    ensure
      @locked=false
    end
  end

  def self.stardust(bag)
    return false unless bag.can_add?(:STARDUST,1)
    before=bag.quantity(:STARDUST)
    pockets=bag.pockets
    snap=Marshal.load(Marshal.dump(pockets))
    begin
      return true if bag.add_all(:STARDUST,1) && bag.quantity(:STARDUST)==before+1
    rescue StandardError
      # Restore the approved pre-mutation inventory below.
    end
    pockets.replace(snap)
    false
  end

  def self.present(phase,school)
    case phase
    when :homeroom
      pbMessage("Jacq: Boas-vindas à turma 1-A! Sou o professor de Biologia. Pode se sentar na segunda fileira.")
    when :staff
      pbMessage("Nemona: Aquela era Geeta, La Primera! Quero que você desafie os oito ginásios e tente alcançar o nível de Campeão.")
    when :cafeteria
      unless $bag.can_add?(:STARDUST,1)
        pbMessage("Arven: Abra espaço na Bolsa para eu poder entregar o presente.")
        return false
      end
      pbMessage("Arven: Preciso de ajuda com os cinco Titãs. As Herba Mystica que eles guardam têm propriedades especiais.")
      pbMessage("Arven: Leve esta Poeira Estelar. Obrigado por me ouvir.")
      pbMessage("Seu Rotom Phone toca. Cassiopeia pede sua ajuda com a Operação Starfall.")
    when :director
      who=school=="Naranja" ? "Sada" : "Turo"
      partner=school=="Naranja" ? "Koraidon" : "Miraidon"
      pbMessage("Clavell: Alguém da Área Zero quer falar com você.")
      pbMessage("#{who}: Conheço #{partner}. Ele precisa recuperar as forças. Posso confiar os cuidados dele a você?")
    when :dorm
      return false unless pbMessage("Descansar na cama do dormitório?",["Sim","Não"],2)==0
      pbMessage("Alguns dias se passam. Um anúncio pede que os alunos se reúnam no pátio.")
    end
    true
  end

  def self.on_room(phase,id,event)
    record(global:$PokemonGlobal,map:$game_map,event:event,id:id,phase:phase,present:method(:present),
      reward:->(kind) {
        case kind
        when :cafeteria then stardust($bag)
        when :dorm then $player.heal_party; true
        else true
        end
      })
  end
end
