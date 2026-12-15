# The Stony Cliff Titan ledger is separate from Victory Road and Starfall.
module PaldeaKlawfTrial
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8014
  KEY="paldea.path_of_legends.klawf.v1".freeze
  STAGES=[:pursuit,:herba_room,:complete].freeze
  LABELS={
    cliff:"Paldea: Klawf at the southern cliffs [QA]",
    chase:"Paldea: Klawf and Arven at the den [QA]",
    meal:"Paldea: Arven shares the Sweet Herba Mystica [QA]",
  }.freeze
  PHASES={cliff:nil,chase: :pursuit,meal: :herba_room}.freeze

  def self.stage(global)
    v=A.current_state(global)[KEY]
    raise ArgumentError,"Unrecognized Klawf progress" unless v.nil? || STAGES.include?(v)
    v
  end

  def self.write(global,prior,to)
    raise "Klawf event lost its ownership" unless A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(KEY=>to).freeze)
  end

  def self.herba_access?(global)
    H.briefed?(global) && [:herba_room,:complete].include?(stage(global))
  end

  def self.dash_unlocked?(global)
    H.briefed?(global) && stage(global)==:complete
  end

  def self.on_step(global:,map:,event:,id:,step:,battle:,feed:,reset:,edition:)
    return :wrong_owner unless PHASES.key?(step) && map && map.map_id==MAP && F.owner?(map,event,id,LABELS.fetch(step))
    return :briefing_required unless H.briefed?(global)
    current=stage(global)
    return :already_done if current==:complete || (step==:cliff && current) || (step==:chase && current==:herba_room)
    return :earlier_phase_required unless current==PHASES.fetch(step)
    return :busy if @working
    dragon={Scarlet: :KORAIDON,Violet: :MIRAIDON}[edition]
    return :wrong_edition unless dragon
    @working=true
    begin
      snapshot=A.current_state(global)
      if step==:meal
        return :not_fed unless feed.call(dragon,:SWEET_HERBA_MYSTICA)==true
        return :unfinished unless A.current_state(global)==snapshot
        write(global,snapshot,:complete)
        return :dash_unlocked
      end
      result=battle.call(step,:KLAWF,step==:chase ? :ARVEN : nil)
      return :unfinished unless A.current_state(global)==snapshot
      if result==2
        reset.call
        return :lost_retry
      end
      return :unfinished unless result==1
      to=step==:cliff ? :pursuit : :herba_room
      write(global,snapshot,to)
      to
    ensure
      @working=false
    end
  end
end
