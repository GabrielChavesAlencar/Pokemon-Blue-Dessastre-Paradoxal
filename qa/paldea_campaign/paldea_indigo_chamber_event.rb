# Authentication of the approved E10 crystal scene is independent of media.
# Without the optional asset manifest the adapter refuses to launch anything.
module PaldeaIndigoChamberEvent
  def self.use(id,event)
    ctx=PaldeaIndigoUnderdepths::P::C.live(id,event)
    state=PaldeaIndigoUnderdepths.state(ctx[:global])[:step]
    if state==:stellar_won
      PaldeaIndigoStellarNative.event(id,event,:capture)
    elsif [:captured,:ended].include?(state)
      :already_captured
    else
      PaldeaIndigoStellarNative.event(id,event,:battle)
    end
  end
end
