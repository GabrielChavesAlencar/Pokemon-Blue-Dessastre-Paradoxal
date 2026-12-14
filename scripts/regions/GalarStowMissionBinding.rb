# Bridges the signed Stow movement courses with the same-owner campaign ledger.
# Never intercepts input globally or mounts a screen on load.
module BlueGalarStowMissionBinding
  def self.prepare(story:,course:,arrived:,verify_victory:,armed:)
    return nil unless story.respond_to?(:course_status)&&story.respond_to?(:contact)&&
      [:start,:steer,:at_trainer?,:finish,:abort].all?{|k|course.respond_to?(k)}&&
      [arrived,verify_victory,armed].all?{|f|f.is_a?(Proc)}
    Binding.new(story,course,arrived,verify_victory,armed)
  end
  class Binding
    def initialize(story,course,arrived,verify,armed)
      @story,@course,@arrived,@verify,@armed=story,course,arrived,verify,armed
    end
    def begin!(receipt)
      return false unless @armed.call==true&&@arrived.call(receipt)==true
      @story.contact(:begin_mission,receipt)
    end
    def start!(index,receipt)
      status=@story.course_status
      return false unless @armed.call==true&&status&&status[:course]==index&&!@run
      @run=index if @course.start(index,receipt)
      @run==index
    end
    def steer(direction,receipt)
      return false unless @armed.call==true&&@run&&@story.course_status&.fetch(:course)==@run
      @course.steer(direction,receipt)
    end
    def trainer!(receipt)
      status=@story.course_status
      return :blocked unless @armed.call==true&&@run&&status&&status[:course]==@run&&@course.at_trainer?(receipt)
      return :already_won if status[:defeated].include?(@run)
      return :retry unless @verify.call(@run,receipt)==true
      @story.contact(:course_trainer_victory,receipt) ? :won : :retry
    end
    def exit!(receipt)
      s=@story.course_status
      return false unless @armed.call==true&&@run&&s&&s[:course]==@run&&s[:defeated].include?(@run)&&
         receipt.is_a?(Hash)&&receipt[:course]==@run&&@course.finish(receipt)
      @run=nil
      @story.contact(:course_exit,receipt)
    end
    def abort!(receipt)
      return false unless @armed.call==true&&@run&&@course.abort(receipt)
      @run=nil
      @story.contact(:leave_or_lose_course,receipt)
    end
  end
  private_constant :Binding
end
