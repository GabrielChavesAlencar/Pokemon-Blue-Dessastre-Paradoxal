# Source-only staging for Lacey's Coastal Plaza trial. No map events load this file
# until the authored court has a signed route from the current Coastal arrival.
# Original question order and mechanic witnessed in:
# https://www.youtube.com/watch?v=w00VJVlkhic
module PaldeaBlueberryLaceyTrial
  C=PaldeaBlueberryCampus
  A=C::A
  COST=50
  KEY="paldea.story.indigo_disk.lacey.quiz.v1".freeze
  COUNT=5
  NEW={question:0,paid:false}.freeze
  ANSWERS=[:cheeks,:eyes,:signed_cup,:pink_minior,:belly].freeze

  def self.state(global)
    log=A.current_state(global).fetch(KEY,NEW)
    unless log.is_a?(Hash) && log.keys.sort==[:paid,:question] &&
           log[:question].is_a?(Integer) && (0..COUNT).cover?(log[:question]) &&
           [true,false].include?(log[:paid]) && (log[:paid] || log[:question]==0)
      raise ArgumentError,"Invalid Lacey quiz receipt"
    end
    log
  end

  def self.member?(global,bag)
    C.open?(global,bag) && C.state(global)[:step]==:member
  end

  def self.valid_scene?(kind,ctx)
    rows=defined?(BLUE_PALDEA_BB_LACEY_TRIAL) ? BLUE_PALDEA_BB_LACEY_TRIAL : {}
    row=rows[kind]
    map,event,id,hero,still_here=ctx.values_at(:map,:event,:id,:hero,:still_here)
    return false unless row && map && hero && still_here && still_here.call
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && C::F.owner?(map,event,id,label)
  end

  def self.enrol(ctx,confirm:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless valid_scene?(:reception,ctx)
    return :locked unless member?(global,bag)
    before=A.current_state(global)
    quiz=state(global)
    return :already_paid if quiz[:paid]
    purse=C.state(global)
    return :insufficient if purse[:bp]<COST
    return :declined unless confirm.call==true
    return :stale unless valid_scene?(:reception,ctx) && member?(global,bag) && A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(
      C::STATE=>purse.merge(bp:purse[:bp]-COST).freeze,KEY=>quiz.merge(paid:true).freeze).freeze)
    :paid
  end

  def self.answer(ctx,given:)
    global,bag=ctx.values_at(:global,:bag)
    return :wrong_owner unless valid_scene?(:lacey,ctx)
    return :locked unless member?(global,bag)
    before=A.current_state(global)
    log=state(global)
    return :locked unless log[:paid]
    question=log[:question]
    return :already_cleared if question==COUNT
    entry=given.call(question)
    return :paused if entry.nil?
    return :stale unless valid_scene?(:lacey,ctx) && member?(global,bag) && A.current_state(global)==before
    return :incorrect unless entry==ANSWERS.fetch(question)
    global.instance_variable_set(A::STORE,before.merge(KEY=>log.merge(question:question+1).freeze).freeze)
    question+1==COUNT ? :cleared : :next
  end

  # Trial completion alone does not win an Elite battle or grant entry to the Championship.
  def self.cleared?(global,bag)
    member?(global,bag) && state(global)[:question]==COUNT
  end
end
