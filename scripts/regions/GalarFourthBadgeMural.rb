# Version-neutral story ledger for Stow, Glimwood and Ballonlea.
# All native actor/contact and battle authentication belongs to the mounted
# adapter. This source alone does not open doors, alter battles, or save the game.
module BlueGalarFourthBadgeMural
  KEY=:@blue_galar_stow_mural_v1
  EDITIONS={
    sword:{leader: :BEA,badge: :GALAR_FIGHTING_BADGE}.freeze,
    shield:{leader: :ALLISTER,badge: :GALAR_GHOST_BADGE}.freeze
  }.freeze
  EDITIONS_BY_REWARD={
    sword:[:BLUE_GALAR_TM42_REVENGE,:BLUE_GALAR_TM77_HEX].freeze,
    shield:[:BLUE_GALAR_TM77_HEX,:BLUE_GALAR_TM42_REVENGE].freeze
  }.freeze
  COURSES=[1,2,3].freeze
  def self.build(meta:,player:,owner:,starter:,edition:,verify:)
    return nil unless meta && player && owner.is_a?(Integer) && starter.is_a?(Integer) &&
      EDITIONS.key?(edition) && verify.is_a?(Proc)
    Story.new(meta,player,owner,starter,edition,verify)
  end

  class Story
    def initialize(meta,player,owner,starter,edition,verify)
      @meta,@player,@owner,@starter,@edition,@verify=meta,player,owner,starter,edition,verify
    end

    def contact(action,receipt)
      snapshot=read
      return false unless snapshot && receipt.is_a?(Hash) && @verify.call(action,receipt,snapshot)==true
      return false unless read==snapshot
      case action
      when :begin_mission
        return false if snapshot[:course] || snapshot[:mission_done] || snapshot[:leader_won]
        write(snapshot,course:1)
      when :course_trainer_victory
        idx=snapshot[:course]
        return false unless COURSES.include?(idx) && !snapshot[:defeated].include?(idx) && receipt[:result]==1
        write(snapshot,defeated:(snapshot[:defeated]+[idx]).sort.freeze)
      when :course_exit
        idx=snapshot[:course]
        return false unless COURSES.include?(idx) && snapshot[:defeated].include?(idx) && receipt[:course]==idx
        idx==3 ? write(snapshot,course:nil,mission_done:true) : write(snapshot,course:idx+1)
      when :leave_or_lose_course
        return false unless snapshot[:course] && !snapshot[:mission_done]
        write(snapshot,course:nil)
      when :leader_win
        return false unless snapshot[:mission_done] && !snapshot[:leader_won] &&
          receipt[:result]==1 && receipt[:leader]==leader_for_edition
        write(snapshot,leader_won:true)
      when :badge_reward
        return false unless snapshot[:leader_won] && !snapshot[:badge] &&
          receipt[:badge]==EDITIONS.fetch(@edition).fetch(:badge) &&
          receipt[:reward]==EDITIONS_BY_REWARD.fetch(@edition).first
        write(snapshot,badge:true)
      when :mural
        return false unless snapshot[:badge] && !snapshot[:mural] &&
          receipt[:result]==1 && receipt[:native_scene_complete]==true
        write(snapshot,mural:true)
      when :opal_win
        return false unless snapshot[:mural] && !snapshot[:opal] && receipt[:result]==1 && receipt[:leader]==:OPAL
        write(snapshot,opal:true)
      when :opal_badge
        return false unless snapshot[:opal] && !snapshot[:opal_badge] &&
          receipt[:badge]==:GALAR_FAIRY_BADGE
        write(snapshot,opal_badge:true)
      else
        false
      end
    end

    def entry_to_glimwood?
      !!read
    end
    def through_glimwood?
      !!read&.fetch(:mural)
    end
    def opal_badge?
      !!read&.fetch(:opal_badge)
    end
    def arena_status
      row=read
      return nil unless row
      {edition:@edition,leader:leader_for_edition,mission_done:row[:mission_done],
       leader_won:row[:leader_won],badge:row[:badge],badge_item:EDITIONS.fetch(@edition).fetch(:badge),
       reward:EDITIONS_BY_REWARD.fetch(@edition).first}.freeze
    end

    def course_status
      row=read
      row&&{course:row[:course],defeated:row[:defeated].dup.freeze,mission_done:row[:mission_done]}.freeze
    end

    def direct_to_stow_arena?
      row=read
      !!(row && row[:mission_done] && !row[:leader_won])
    end

    private
    def leader_for_edition
      EDITIONS.fetch(@edition).fetch(:leader)
    end
    def read
      return nil unless $PokemonGlobal.equal?(@meta) && $player.equal?(@player) && $player.id==@owner
      defaults={schema:1,owner:@owner,starter:@starter,edition:@edition,course:nil,defeated:[].freeze,
                mission_done:false,leader_won:false,badge:false,mural:false,opal:false,opal_badge:false}.freeze
      return defaults unless @meta.instance_variable_defined?(KEY)
      row=@meta.instance_variable_get(KEY)
      return nil unless row.is_a?(Hash) && row.keys.sort==defaults.keys.sort &&
        row.values_at(:schema,:owner,:starter,:edition)==defaults.values_at(:schema,:owner,:starter,:edition)
      f=row[:defeated]
      return nil unless f.is_a?(Array) && f==f.uniq.sort && (f-COURSES).empty? &&
        (row[:course].nil?||COURSES.include?(row[:course])) &&
        [:mission_done,:leader_won,:badge,:mural,:opal,:opal_badge].all?{|k|row[k]==true||row[k]==false} &&
        (!row[:mission_done]||(row[:course].nil? && f==COURSES)) &&
        (!row[:leader_won]||row[:mission_done]) && (!row[:badge]||row[:leader_won]) &&
        (!row[:mural]||row[:badge]) && (!row[:opal]||row[:mural]) && (!row[:opal_badge]||row[:opal])
      row
    end
    def write(old,**delta)
      return false unless read==old
      @meta.instance_variable_set(KEY,old.merge(delta).freeze)
      true
    end
  end
  private_constant :Story

  # The adapter selects the exact authored actor and a completed native turn.
  # Responses change stat stages; they are not story progression requirements.
  QUIZ={
    trainer_a:{1=>[[:POISON,:STEEL],[:ATTACK,:SPECIAL_ATTACK],1]},
    trainer_b:{1=>[[:ANNETTE],[:SPEED],1]},
    trainer_c:{1=>[[:OMELETS],[:DEFENSE,:SPECIAL_DEFENSE],1]},
    opal:{1=>[[:WIZARD],[:SPEED],2],4=>[[:PURPLE],[:DEFENSE,:SPECIAL_DEFENSE],2],
          8=>[[:AGE16],[:ATTACK,:SPECIAL_ATTACK],2]}
  }.transform_values{|table|table.transform_values{|row|row.map{|v|v.is_a?(Array) ? v.freeze : v}.freeze}.freeze}.freeze

  def self.quiz_effect(actor,completed_turn,answer)
    exact=QUIZ[actor]&.fetch(completed_turn,nil)
    return nil unless exact && answer.is_a?(Symbol)
    accepted,stats,n=exact
    [stats,accepted.include?(answer) ? n : -n].freeze
  end
end
