# Add the Indigo itinerary to the existing Zero Lab elevator without erasing its base route.
module PaldeaIndigoDepthsEntry
  D=PaldeaIndigoUnderdepths
  OPEN=[:exploring,:stellar_won,:captured,:ended].freeze

  def self.redirect(ctx,edition:,confirm:)
    return :wrong_owner unless D.at?(:elevator,ctx)
    g,bag=ctx.values_at(:global,:bag)
    return :locked unless D::P.champion?(g,bag) && [:Scarlet,:Violet].include?(edition) && bag.quantity(D::DISK)>0
    row=D.state(g)
    if row[:step]==:disk
      return D.step(:elevator,ctx,edition:edition,present:confirm)==:exploring ? :redirect : :locked
    end
    return :locked unless OPEN.include?(row[:step]) && row[:edition]==edition
    before=D::A.current_state(g)
    return :declined unless confirm.call==true
    return :stale unless D.at?(:elevator,ctx) && D::A.current_state(g)==before
    :redirect
  end

  def self.return_route?(ctx)
    return false unless D.at?(:return_to_lab,ctx)
    g,bag=ctx.values_at(:global,:bag)
    D::P.champion?(g,bag) && OPEN.include?(D.state(g)[:step])
  end

  def self.elevator?(id,event)
    return false unless defined?(PaldeaAreaZeroFinale) && PaldeaAreaZeroFinale.respond_to?(:opening_edition)
    ctx=D::P::C.live(id,event)
    edition=PaldeaAreaZeroFinale.opening_edition(ctx[:global])
    redirect(ctx,edition:edition,confirm:-> {pbConfirmMessage("Usar o Disco Índigo para descer às Profundezas?")})==:redirect
  end

  def self.back?(id,event)
    ctx=D::P::C.live(id,event)
    return_route?(ctx)
  end
end
