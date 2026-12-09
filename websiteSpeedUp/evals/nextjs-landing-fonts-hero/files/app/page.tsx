export default function Home() {
  return (
    <main>
      <section className="hero">
        <div className="hero__copy">
          <h1>Support that feels personal, at any scale.</h1>
          <p>BrightDesk brings email, chat and your help center into one calm inbox.</p>
          <a className="button" href="/signup">Start free trial</a>
        </div>
        <img className="hero__image" src="/hero.jpg" alt="A support team laughing around a laptop" />
      </section>

      <section className="features">
        <article>
          <img src="/feature-inbox.png" alt="" />
          <h3>Shared inbox</h3>
          <p>Every conversation in one place, with clear owners.</p>
        </article>
        <article>
          <img src="/feature-chat.png" alt="" />
          <h3>Live chat</h3>
          <p>Answer customers on your site in seconds.</p>
        </article>
        <article>
          <img src="/feature-kb.png" alt="" />
          <h3>Knowledge base</h3>
          <p>Publish answers once, deflect tickets forever.</p>
        </article>
      </section>
    </main>
  );
}
