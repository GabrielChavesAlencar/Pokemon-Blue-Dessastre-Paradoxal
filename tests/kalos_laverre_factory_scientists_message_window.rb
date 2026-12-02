# Standalone interface test for the one QA scene adapter; not a native game proof.
require_relative "../qa/kalos_laverre_factory_scientists_windows/check_laverre_factory_scientists"

module System
  def self.uptime; 1; end
end
Proof=KalosLaverreFactoryScientistsWindowsProof
def Proof.trace(_msg); end

class Window_AdvancedTextPokemon
  attr_reader :acks
  attr_accessor :paused
  def initialize
    @acks=0
    @paused=false
  end
  def pausing?; @paused; end
  def busy?; @paused; end
  def position; 40; end
  def resume
    @acks+=1
    @paused=false
  end
end

class StockSceneInterface
  attr_reader :window,:other,:native_calls,:native_updates,:sounds
  def initialize(scenario)
    @scenario=scenario
    @window=Window_AdvancedTextPokemon.new
    @other=Window_AdvancedTextPokemon.new
    @sprites={"messageWindow"=>@window}
    @native_calls=0
    @native_updates=0
    @sounds=0
  end
  def pbUpdate(_window=nil)
    @native_updates+=1
    :real_update
  end
  def pbPlayDecisionSE; @sounds+=1; end
  def pbDisplayMessage(_text,brief=false)
    @native_calls+=1
    @other.paused=true
    pbUpdate(@other)
    loops={plain:0,paged:1,stuck:5}.fetch(@scenario)
    loops.times do
      @window.paused=true
      raise "original frame not called" unless pbUpdate(@window)==:real_update
    end
    yield if block_given?
    brief ? :native_brief_done : :native_done
  end
end

class Scene < StockSceneInterface
  prepend Proof::NativeInputs
end
def expect(condition,message); raise message unless condition; end

plain=Scene.new(:plain)
expect(plain.pbDisplayMessage("ordinary message")==:native_done,"ordinary stock message not preserved")
expect(plain.window.acks==0 && plain.other.acks==0 && plain.sounds==0,"ack escaped to non-pausing window")
paged=Scene.new(:paged)
callbacks=0
ret=paged.pbDisplayMessage("Treinador de Kalos Serena sent out Meowstic!\r\nGo! Mewtwo!",true) { callbacks+=1 }
expect(ret==:native_brief_done && paged.native_calls==1 && paged.native_updates==2 && callbacks==1,"stock method or block bypassed")
expect(paged.window.acks==1 && paged.other.acks==0 && paged.sounds==1 && Proof::INTRO_ACKS==[1],"wrong real window or page count")
paged.window.paused=true
paged.pbUpdate(paged.window)
expect(paged.window.acks==1 && paged.window.pausing?,"scope leaked outside native message")
stuck=Scene.new(:stuck)
caught=false
begin
  stuck.pbDisplayMessage("too many pages")
rescue RuntimeError => error
  caught=error.message.include?("invalid or repeated native battle message page pause")
end
expect(caught && stuck.window.acks==4,"continued through unbounded page loop")
stuck.pbUpdate(stuck.window)
expect(stuck.window.acks==4,"faulted scope leaked")
puts "KALOS_FACTORY_SCIENTISTS_QA_MESSAGE_PAGE_SCOPE_OK"
