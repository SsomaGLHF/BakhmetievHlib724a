using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.EntityFrameworkCore;
using QuizApp.Data;
using QuizApp.Models;

namespace QuizApp.Controllers
{
    public class QuiztasksController : Controller
    {
        private readonly ApplicationDbContext _context;

        public QuiztasksController(ApplicationDbContext context)
        {
            _context = context;
        }

        // GET: Quiztasks
        public async Task<IActionResult> Index()
        {
            return View(await _context.Quiztask.ToListAsync());
        }

        // GET: ShowSearchForm
        public IActionResult ShowSearchForm()
        {
            return View();
        }

        // Post: ShowSearchResults
        public async Task<IActionResult> ShowSearchResults(string SearchPhrase)
        {
            SearchPhrase ??= string.Empty;
            ViewData["SearchPhrase"] = SearchPhrase;
            return View("Index", await _context.Quiztask.Where(j => j.QuizQuestion.Contains(SearchPhrase)).ToListAsync());
        }

        // GET: Quiztasks/Details/5
        public async Task<IActionResult> Details(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var quiztask = await _context.Quiztask
                .FirstOrDefaultAsync(m => m.Id == id);
            if (quiztask == null)
            {
                return NotFound();
            }

            return View(quiztask);
        }

        // GET: Quiztasks/Create
        [Authorize]
        public IActionResult Create()
        {
            return View();
        }

        // POST: Quiztasks/Create
        // To protect from overposting attacks, enable the specific properties you want to bind to.
        // For more details, see http://go.microsoft.com/fwlink/?LinkId=317598.
        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> Create([Bind("Id,QuizQuestion,QuizAnswer")] Quiztask quiztask)
        {
            if (ModelState.IsValid)
            {
                quiztask.Owner = User.Identity?.Name;
                _context.Add(quiztask);
                await _context.SaveChangesAsync();
                return RedirectToAction(nameof(Index));
            }
            return View(quiztask);
        }

        // GET: Quiztasks/Edit/5
        [Authorize]
        public async Task<IActionResult> Edit(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var quiztask = await _context.Quiztask.FindAsync(id);
            if (quiztask == null)
            {
                return NotFound();
            }
            return View(quiztask);
        }

        // POST: Quiztasks/Edit/5
        // To protect from overposting attacks, enable the specific properties you want to bind to.
        // For more details, see http://go.microsoft.com/fwlink/?LinkId=317598.
        [Authorize]
        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> Edit(int id, [Bind("Id,QuizQuestion,QuizAnswer")] Quiztask quiztask)
        {
            if (id != quiztask.Id)
            {
                return NotFound();
            }

            if (ModelState.IsValid)
            {
                try
                {
                    quiztask.Owner = await _context.Quiztask.AsNoTracking()
                        .Where(q => q.Id == id).Select(q => q.Owner).FirstOrDefaultAsync();
                    _context.Update(quiztask);
                    await _context.SaveChangesAsync();
                }
                catch (DbUpdateConcurrencyException)
                {
                    if (!QuiztaskExists(quiztask.Id))
                    {
                        return NotFound();
                    }
                    else
                    {
                        throw;
                    }
                }
                return RedirectToAction(nameof(Index));
            }
            return View(quiztask);
        }

        // GET: Quiztasks/Delete/5
        [Authorize]
        public async Task<IActionResult> Delete(int? id)
        {
            if (id == null)
            {
                return NotFound();
            }

            var quiztask = await _context.Quiztask
                .FirstOrDefaultAsync(m => m.Id == id);
            if (quiztask == null)
            {
                return NotFound();
            }

            return View(quiztask);
        }

        // POST: Quiztasks/Delete/5
        [Authorize]
        [HttpPost, ActionName("Delete")]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> DeleteConfirmed(int id)
        {
            var quiztask = await _context.Quiztask.FindAsync(id);
            if (quiztask != null)
            {
                _context.Quiztask.Remove(quiztask);
            }

            await _context.SaveChangesAsync();
            return RedirectToAction(nameof(Index));
        }

        private bool QuiztaskExists(int id)
        {
            return _context.Quiztask.Any(e => e.Id == id);
        }
    }
}
